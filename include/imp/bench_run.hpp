#pragma once

#include "imp/bench.hpp"
#include "imp/csv_logger.hpp"
#include "imp/ompl_rrtconnect.hpp"

#include <algorithm>
#include <cerrno>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <iomanip>
#include <limits>
#include <locale>
#include <sstream>
#include <stdexcept>
#include <system_error>
#include <utility>
#include <vector>

#include <unistd.h>

namespace imp::bench {

// A valid ID may have no linked adapter for the requested dimension
class BackendUnavailable : public std::runtime_error {
 public:
  using std::runtime_error::runtime_error;
};

// Validation at the runner boundary is distinct from an exception raised by an adapter
class InvalidBenchmarkInput : public std::invalid_argument {
 public:
  using std::invalid_argument::invalid_argument;
};

namespace detail {
namespace fs = std::filesystem;

inline void validateConfig(const BenchConfig& c) {
  const auto& o = c.options;
  const auto& b = o.limits;
  const auto positive = [](double x) { return std::isfinite(x) && x > 0; };
  try {
    plannerName(o.planner);
  } catch (const std::invalid_argument& error) {
    throw InvalidBenchmarkInput(error.what());
  }
  if (!positive(o.log_interval_ms) || !positive(o.eta) || !positive(o.clearance_step))
    throw InvalidBenchmarkInput("Invalid log interval, eta or clearance step");
  if ((!b.time_ms && !b.iterations && !b.collision_checks) ||
      (b.time_ms && !positive(*b.time_ms)) || b.iterations == 0 || b.collision_checks == 0)
    throw InvalidBenchmarkInput("Expected at least one active budget and positive limits");
  if (c.dump_file) {
    const auto leaf = c.dump_file->filename();
    if (leaf.empty() || leaf == "." || leaf == "..")
      throw InvalidBenchmarkInput("Expected a file name for tree dump");
  }
  if (o.planner == PlannerId::ompl_rrtconnect) {
    if (!b.time_ms || b.iterations || b.collision_checks || c.dump_file)
      throw InvalidBenchmarkInput("RRT-Connect requires a time budget and does not support tree dumps");
    // Bound synthetic rows before a single solve can request an impractical CSV
    constexpr double max_grid_points = 1'000'000;
    if (max_grid_points * o.log_interval_ms < *b.time_ms)
      throw InvalidBenchmarkInput("OMPL replay exceeds 1000000 grid points: increase --log-interval-ms");
  } else if (!positive(o.gamma_factor) || !std::isfinite(o.goal_bias) ||
             o.goal_bias < 0 || o.goal_bias > 1) {
    throw InvalidBenchmarkInput("Invalid gamma factor or goal bias");
  }
  if (c.csv_file.extension() != ".csv") throw InvalidBenchmarkInput("Expected a .csv output path");
}

inline void validatePaths(const BenchConfig& c, const fs::path& meta) {
  std::vector<fs::path> paths{c.scene_file, c.csv_file, meta};
  if (c.dump_file) paths.push_back(*c.dump_file);
  std::vector<fs::path> resolved;
  for (const auto& path : paths) {
    if (path.empty()) throw InvalidBenchmarkInput("Empty benchmark path");
    const auto canonical = fs::weakly_canonical(fs::absolute(path));
    for (const auto& other : resolved) {
      const auto common = std::mismatch(canonical.begin(), canonical.end(), other.begin(), other.end());
      if (common.first == canonical.end() || common.second == other.end() ||
          (fs::exists(canonical) && fs::exists(other) && fs::equivalent(canonical, other)))
        throw InvalidBenchmarkInput("Conflicting benchmark path: " + path.string());
    }
    resolved.push_back(canonical);
  }
  for (std::size_t i = 1; i < paths.size(); ++i) {
    const auto status = fs::symlink_status(paths[i]);
    if (fs::exists(status) && (i == 1 || !fs::is_regular_file(status)))
      throw std::runtime_error("Output already exists or is not a regular file: " + paths[i].string());
  }
}

// Each temporary lives on the destination filesystem so rename can publish a complete file
class PendingFile {
 public:
  explicit PendingFile(const fs::path& path) : destination_(path), temp_(path.string() + ".tmp.XXXXXX") {
    if (path.has_parent_path()) fs::create_directories(path.parent_path());
    const int fd = ::mkstemp(temp_.data());
    if (fd < 0) throw std::system_error(errno, std::generic_category(), "Create temporary for " + path.string());
    try {
      if (::close(fd) != 0) throw std::system_error(errno, std::generic_category(), "Close " + temp_);
      stream.exceptions(std::ios::failbit | std::ios::badbit);
      stream.open(temp_, std::ios::binary);
    } catch (...) {
      ::unlink(temp_.c_str());
      throw;
    }
  }
  PendingFile(const PendingFile&) = delete;
  PendingFile& operator=(const PendingFile&) = delete;
  ~PendingFile() {
    if (!temp_.empty()) ::unlink(temp_.c_str());
  }
  void close() {
    stream.flush();
    stream.close();
  }
  void publish() {
    fs::rename(temp_, destination_);
    temp_.clear();
  }
  std::ofstream stream;
 private:
  fs::path destination_;
  std::string temp_;
};

inline std::uint64_t peakMemoryKb() {
  std::ifstream status("/proc/self/status");
  std::string line;
  while (std::getline(status, line)) {
    if (line.compare(0, 6, "VmHWM:") != 0) continue;
    std::istringstream value(line.substr(6));
    value.imbue(std::locale::classic());
    std::uint64_t kb;
    std::string unit;
    if (value >> kb >> unit && unit == "kB") return kb;
    break;
  }
  throw std::runtime_error("Cannot read VmHWM in kB from /proc/self/status");
}

class PlanningClock {
 public:
  explicit PlanningClock(const Now& now) : now_(now) {}
  void resume() { since_ = now_(); }
  void pause() {
    if (since_) {
      active_ += now_() - *since_;
      since_.reset();
    }
  }
  double elapsedMs() const {
    auto duration = active_;
    if (since_) duration += now_() - *since_;
    return std::chrono::duration<double, std::milli>(duration).count();
  }
  template <class F>
  void whilePaused(F action) {
    const bool running = since_.has_value();
    pause();
    try {
      action();
    } catch (...) {
      if (running) resume();
      throw;
    }
    if (running) resume();
  }
 private:
  const Now& now_;
  std::optional<std::chrono::steady_clock::time_point> since_;
  std::chrono::steady_clock::duration active_{};
};

template <int D>
class TreeWriter final : public TreeEvents<D> {
 public:
  TreeWriter(std::ostream& out, PlanningClock& clock) : out_(out), clock_(clock) {
    out_.imbue(std::locale::classic());
    out_ << std::setprecision(std::numeric_limits<double>::max_digits10);
  }
  void add(std::uint64_t iter, int id, int parent, const State<D>& state) override {
    clock_.whilePaused([&] {
      out_ << iter << " add " << id << ' ' << parent;
      for (int axis = 0; axis < D; ++axis) out_ << ' ' << state[axis];
      out_ << '\n';
    });
  }
  void rewire(std::uint64_t iter, int id, int parent) override {
    clock_.whilePaused([&] { out_ << iter << " rewire " << id << ' ' << parent << '\n'; });
  }
  void best(std::uint64_t iter, double cost) override {
    clock_.whilePaused([&] { out_ << iter << " best " << cost << '\n'; });
  }
 private:
  std::ostream& out_;
  PlanningClock& clock_;
};

inline bool sameObservation(const CsvRow& a, const CsvRow& b) {
  if (a.elapsed_ms != b.elapsed_ms || a.iter != b.iter || a.nodes_expanded != b.nodes_expanded ||
      a.collision_checks != b.collision_checks || a.best.has_value() != b.best.has_value())
    return false;
  return !a.best || (a.best->length == b.best->length && a.best->clearance == b.best->clearance &&
                     a.best->smoothness == b.best->smoothness);
}

template <int D>
class BenchmarkControl final : public RunControl {
 public:
  BenchmarkControl(const BenchConfig& config, const Scene<D>& scene, CollisionChecker<D>& checker,
                   PlanningClock& clock, CsvLogger& csv)
      : c_(config), scene_(scene), checker_(checker), clock_(clock), csv_(csv),
        next_log_(config.options.log_interval_ms) {}

  double elapsedMs() const override { return clock_.elapsedMs(); }
  std::optional<StopReason> beforeValidation() const override {
    const auto& b = c_.options.limits;
    if (b.time_ms && elapsedMs() >= *b.time_ms) return StopReason::time_limit;
    if (b.collision_checks && checks() >= *b.collision_checks) return StopReason::check_limit;
    return std::nullopt;
  }
  std::optional<StopReason> beforeIteration(std::uint64_t completed) const override {
    if (auto reason = beforeValidation()) return reason;
    const auto cap = c_.options.limits.iterations;
    if (cap && completed >= *cap) return StopReason::iteration_limit;
    return std::nullopt;
  }
  bool logDue() const override { return elapsedMs() >= next_log_; }

  void report(Progress progress, const MeasureBest& measure) override {
    ensureActive();
    try {
      if (c_.options.planner == PlannerId::ompl_rrtconnect)
        throw std::logic_error("RRT-Connect reports its single solve through finish");
      clock_.whilePaused([&] {
        const double ms = elapsedMs();
        if (ms < next_log_) return;
        auto row = observe(ms, progress, readCounters(), measure);
        if (row.best) {
          if (!first_observed_solution_) first_observed_solution_ = ms;
        } else {
          if (first_observed_solution_) throw std::logic_error("Planner lost the best known path");
          last_unsolved_ = ms;
        }
        if (pending_) csv_.write(*pending_);
        pending_ = std::move(row);
        const double interval = c_.options.log_interval_ms;
        const double tick = std::floor(ms / interval);
        // The quotient can round up even when the tick time is still ahead
        next_log_ = tick * interval;
        if (next_log_ <= ms) next_log_ = (tick + 1) * interval;
        if (next_log_ <= ms) next_log_ = (tick + 2) * interval;
        if (!std::isfinite(tick) || next_log_ <= ms)
          next_log_ = std::nextafter(ms, std::numeric_limits<double>::infinity());
      });
    } catch (...) {
      phase_ = Phase::failed;
      throw;
    }
  }

  void finish(StopReason reason, Progress progress, const MeasureBest& measure,
              std::optional<double> first) override {
    finishMeasured(reason, [&progress] { return progress; }, measure, first);
  }

  void finishMeasured(StopReason reason, const MeasureProgress& measure_progress,
                      const MeasureBest& measure_best, std::optional<double> first) override {
    ensureActive();
    try {
      clock_.pause();
      const double ms = elapsedMs();
      const auto counters = readCounters();
      const auto progress = measureChecked(counters, measure_progress);
      auto row = observe(ms, progress, counters, measure_best);
      if (first_observed_solution_ && !row.best)
        throw std::logic_error("Planner lost the best known path at finish");
      if ((first && (!row.best || !std::isfinite(*first) || *first < last_unsolved_.value_or(0) ||
                     *first > first_observed_solution_.value_or(row.elapsed_ms))) ||
          (row.best && !first))
        throw std::logic_error("Inconsistent first exact solution time");
      if (pending_ && !sameObservation(*pending_, row)) csv_.write(*pending_);
      pending_.reset();
      final_counters_ = counters;
      result_ = RunResult{reason, ms, progress, *row.collision_checks, row.best, first};
      pending_ = std::move(row);
      phase_ = Phase::finished;
    } catch (...) {
      phase_ = Phase::failed;
      throw;
    }
  }

  RunResult complete() {
    if (phase_ != Phase::finished)
      throw std::logic_error("Backend must finish exactly once successfully");
    if (readCounters() != final_counters_) throw std::logic_error("Collision checks after finish");
    pending_->peak_memory_kb = peakMemoryKb();
    if (c_.options.planner == PlannerId::ompl_rrtconnect)
      replay(*pending_, result_->first_solution_ms);
    else
      csv_.write(*pending_);
    return *result_;
  }

 private:
  enum class Phase { planning, measuring, finished, failed };
  using Counters = std::pair<std::uint64_t, std::uint64_t>;

  Counters readCounters() const { return {checker_.stateChecks(), checker_.motionChecks()}; }
  std::uint64_t checks() const { return checker_.stateChecks() + checker_.motionChecks(); }
  void ensureActive() {
    if (phase_ != Phase::planning) {
      phase_ = Phase::failed;
      throw std::logic_error("Backend reported during measurement or after failure or finish");
    }
  }
  template <class Callback>
  auto measureChecked(const Counters& counters, const Callback& callback) {
    phase_ = Phase::measuring;
    auto value = callback();
    if (phase_ != Phase::measuring)
      throw std::logic_error("Measurement attempted to report or finish the run");
    if (readCounters() != counters) throw std::logic_error("Measurement changed planning counters");
    phase_ = Phase::planning;
    return value;
  }
  CsvRow observe(double ms, Progress p, const Counters& counters, const MeasureBest& measure_best) {
    if (c_.options.planner != PlannerId::ompl_rrtconnect && (!p.iterations || !p.tree_size))
      throw std::logic_error("RRT* progress requires iteration and tree size");
    auto best = measureChecked(counters, measure_best);
    validateMeasurements(ms, best);
    return {c_.options.planner, scene_.id, D, c_.seed, c_.run_id, p.iterations, ms, best,
            counters.first + counters.second, p.tree_size, std::nullopt};
  }
  void replay(const CsvRow& final, std::optional<double> first) {
    CsvRow row = final;
    row.iter.reset();
    row.collision_checks.reset();
    row.nodes_expanded.reset();
    row.peak_memory_kb.reset();
    const auto& options = c_.options;
    const double budget = *options.limits.time_ms;
    bool wrote_final = false;
    for (std::uint64_t tick = 1; ; ++tick) {
      const double ms = std::min(budget, tick * options.log_interval_ms);
      // Merge one measured completion with the comparison grid in time order
      if (!wrote_final && final.elapsed_ms <= ms) {
        csv_.write(final);
        wrote_final = true;
      }
      if (ms != final.elapsed_ms) {
        row.elapsed_ms = ms;
        row.best = first && ms >= *first ? final.best : std::nullopt;
        csv_.write(row);
      }
      if (ms == budget) break;
    }
    if (!wrote_final) csv_.write(final);
  }

  const BenchConfig& c_;
  const Scene<D>& scene_;
  CollisionChecker<D>& checker_;
  PlanningClock& clock_;
  CsvLogger& csv_;
  double next_log_;
  Phase phase_ = Phase::planning;
  Counters final_counters_{};
  std::optional<double> first_observed_solution_;
  std::optional<double> last_unsolved_;
  std::optional<CsvRow> pending_;
  std::optional<RunResult> result_;
};

inline const char* stopName(StopReason reason) {
  switch (reason) {
    case StopReason::time_limit: return "time_limit";
    case StopReason::check_limit: return "check_limit";
    case StopReason::iteration_limit: return "iteration_limit";
    case StopReason::planner_finished: return "planner_finished";
  }
  throw std::invalid_argument("Unknown stop reason");
}

inline std::string decimal(double value) {
  std::ostringstream out;
  out.imbue(std::locale::classic());
  out << std::setprecision(std::numeric_limits<double>::max_digits10) << value;
  return out.str();
}

inline Metadata runMetadata(const BenchConfig& c, const std::string& scene, int dim, const RunResult& r) {
  const auto& o = c.options;
  const auto& b = o.limits;
  Metadata meta{
      {"planner", plannerName(o.planner)},
      {"scene_id", scene},
      {"scene_file", c.scene_file.string()},
      {"dim", std::to_string(dim)},
      {"seed", std::to_string(c.seed)},
      {"run_id", std::to_string(c.run_id)},
      {"eta", decimal(o.eta)},
      {"clearance_step", decimal(o.clearance_step)},
      {"log_interval_ms", decimal(o.log_interval_ms)},
      {"max_time_ms", b.time_ms ? decimal(*b.time_ms) : ""},
      {"max_iterations", b.iterations ? std::to_string(*b.iterations) : ""},
      {"max_collision_checks", b.collision_checks ? std::to_string(*b.collision_checks) : ""},
      {"stop_reason", stopName(r.reason)},
      {"elapsed_ms", decimal(r.elapsed_ms)},
      {"first_solution_ms", r.first_solution_ms ? decimal(*r.first_solution_ms) : ""}};
  if (o.planner == PlannerId::ompl_rrtconnect) {
    meta["ompl_seed"] = std::to_string(effectiveOmplSeed(c.seed));
  } else {
    meta["gamma_factor"] = decimal(o.gamma_factor);
    meta["goal_bias"] = decimal(o.goal_bias);
    meta["rewire"] = o.rewire ? "true" : "false";
  }
  return meta;
}

template <int D>
RunResult executeRun(const BenchConfig& c, SelectPlanner<D> select, const Now& now) {
  const auto scene = Scene<D>::load(c.scene_file.string());
  CollisionChecker<D> checker(scene);
  if (!checker.isValid(scene.start)) throw InvalidBenchmarkInput("Scene start collides with an obstacle");
  if (!checker.isValid(scene.goal)) throw InvalidBenchmarkInput("Scene goal collides with an obstacle");
  const auto execute = select ? select(c.options.planner) : nullptr;
  if (!execute) throw BackendUnavailable(std::string(plannerName(c.options.planner)) +
                                        " unavailable for dimension " + std::to_string(D));

  auto meta_path = c.csv_file;
  meta_path.replace_extension(".meta");
  validatePaths(c, meta_path);
  PendingFile csv_file(c.csv_file), meta_file(meta_path);
  std::optional<PendingFile> dump_file;
  std::optional<TreeWriter<D>> tree;
  PlanningClock clock(now);
  if (c.dump_file) {
    dump_file.emplace(*c.dump_file);
    tree.emplace(dump_file->stream, clock);
  }
  CsvLogger csv(csv_file.stream);
  BenchmarkControl<D> control(c, scene, checker, clock, csv);
  std::mt19937_64 rng(c.seed);
  PlannerContext<D> context{scene, c.options, c.seed, rng, checker, control, tree ? &*tree : nullptr};
  checker.resetCounters();
  clock.resume();
  execute(context);
  auto result = control.complete();
  writeMetadata(meta_file.stream, runMetadata(c, scene.id, D, result));

  csv_file.close();
  meta_file.close();
  if (dump_file) dump_file->close();
  // Batch runs are sequential and the CSV name is the completion marker for AS13
  validatePaths(c, meta_path);
  meta_file.publish();
  if (dump_file) dump_file->publish();
  csv_file.publish();
  return result;
}

}  // namespace detail

inline RunResult runBenchmark(const BenchConfig& config, const Backends& backends,
                              Now now = std::chrono::steady_clock::now) {
  detail::validateConfig(config);
  switch (readSceneDim(config.scene_file.string())) {
    case 2: return detail::executeRun<2>(config, backends.select2, now);
    case 3: return detail::executeRun<3>(config, backends.select3, now);
    case 4: return detail::executeRun<4>(config, backends.select4, now);
    default: throw InvalidBenchmarkInput("Benchmark scene dimension must be 2, 3 or 4");
  }
}

}  // namespace imp::bench
