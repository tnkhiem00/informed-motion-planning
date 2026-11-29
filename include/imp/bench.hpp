#pragma once

#include <chrono>
#include <cstdint>
#include <filesystem>
#include <functional>
#include <optional>
#include <random>

#include "imp/collision_checker.hpp"
#include "imp/scene.hpp"
#include "imp/types.hpp"

namespace imp::bench {

enum class PlannerId { rrt_star, informed_rrt_star, ompl_rrtconnect };
enum class StopReason { time_limit, iteration_limit, check_limit, planner_finished };

// A missing limit is disabled. Stop when the first active planning budget is reached
struct Limits {
  std::optional<double> time_ms;
  std::optional<std::uint64_t> iterations;
  std::optional<std::uint64_t> collision_checks;
};

// Effective options, validated and filled in by the runner before calling a planner
struct PlannerOptions {
  PlannerId planner;
  double eta;
  double gamma_factor;
  double goal_bias;
  bool rewire;
  double clearance_step;
  double log_interval_ms;
  Limits limits;
};

struct BenchConfig {
  PlannerOptions options;
  std::uint32_t seed;
  std::uint64_t run_id;
  std::filesystem::path scene_file;
  std::filesystem::path csv_file;
  std::optional<std::filesystem::path> dump_file;
};

// A disengaged field is unobserved. Zero is a measured value
struct Progress {
  std::optional<std::uint64_t> iterations;
  std::optional<std::uint64_t> tree_size;
};

struct PathQuality {
  double length;
  double clearance;
  double smoothness;
};

// Called synchronously by report/finish while the path is live and the clock is paused
// Return nullopt until there is a path to the exact goal. The callback is never retained
// Keep the best known path available once found and leave planning counters unchanged
// Do not call report or finish from inside the callback
using MeasureBest = std::function<std::optional<PathQuality>()>;

struct RunResult {
  StopReason reason;
  double elapsed_ms;
  Progress progress;
  std::uint64_t collision_checks;
  std::optional<PathQuality> best;
  std::optional<double> first_solution_ms;
};

template <int D>
class TreeEvents {
 public:
  virtual ~TreeEvents() = default;
  virtual void add(std::uint64_t iter, int id, int parent, const State<D>& state) = 0;
  virtual void rewire(std::uint64_t iter, int id, int new_parent) = 0;
  virtual void best(std::uint64_t iter, double cost) = 0;
};

class RunControl {
 public:
  virtual ~RunControl() = default;
  // Active planning time excludes metric computation and log I/O
  virtual double elapsedMs() const = 0;
  // Check time, collision checks and completed iterations before starting a new iteration
  virtual std::optional<StopReason> beforeIteration(std::uint64_t completed) const = 0;
  // Check time and collision checks immediately before each planning validation call
  virtual std::optional<StopReason> beforeValidation() const = 0;

  virtual bool logDue() const = 0;
  // Report a consistent planner state. Snapshot time and checks before measuring the path
  virtual void report(Progress progress, const MeasureBest& measure) = 0;
  // Call exactly once, before returning from the adapter, to freeze the final observation
  // Every solved run supplies the first exact solution time from elapsedMs()
  // AS09 calls solve once with the remaining budget and measures its final path inside measure
  virtual void finish(StopReason reason, Progress progress, const MeasureBest& measure,
                      std::optional<double> first_solution_ms) = 0;
};

// The runner owns the referenced objects for the duration of one synchronous run
template <int D>
struct PlannerContext {
  const Scene<D>& scene;
  const PlannerOptions& options;
  std::uint32_t seed;
  std::mt19937_64& rng;
  // Shared planning counters start after preflight. Metrics must leave them unchanged
  CollisionChecker<D>& checker;
  RunControl& control;
  TreeEvents<D>* tree_events;  // nullptr when tree dumping is disabled
};

template <int D>
using ExecutePlanner = void (*)(PlannerContext<D>&);

// A selector returns nullptr when the requested backend is unavailable
template <int D>
using SelectPlanner = ExecutePlanner<D> (*)(PlannerId);

struct Backends {
  SelectPlanner<2> select2;
  SelectPlanner<3> select3;
  SelectPlanner<4> select4;
};

using Now = std::function<std::chrono::steady_clock::time_point()>;

// Include imp/bench_run.hpp in translation units that call the runner
inline RunResult runBenchmark(const BenchConfig& config, const Backends& backends,
                              Now now = std::chrono::steady_clock::now);

}  // namespace imp::bench
