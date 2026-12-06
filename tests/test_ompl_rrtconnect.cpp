#include "imp/bench_run.hpp"
#include "imp/ompl_rrtconnect.hpp"
#include "imp/path_metrics.hpp"
#include "ompl_adapters.hpp"
#include "ompl_rrtconnect_internal.hpp"

#include <ompl/base/PlannerData.h>
#include <ompl/geometric/PathGeometric.h>
#include <ompl/util/RandomNumbers.h>

#include <gtest/gtest.h>

#include <filesystem>
#include <fstream>
#include <iterator>
#include <limits>
#include <set>
#include <type_traits>

namespace {
using namespace imp::bench;
namespace ob = ompl::base;

class OmplRRTConnect : public ::testing::Test {
 protected:
  static void SetUpTestSuite() {
    static const bool seeded = [] {
      ompl::RNG::setSeed(7);
      return true;
    }();
    (void)seeded;
  }

  // Each clock read advances one millisecond, independently of machine speed
  Now now = [this] {
    const auto ms = next_ms++;
    if (!published_ms && planner && planner->getProblemDefinition() &&
        planner->getProblemDefinition()->hasExactSolution()) published_ms = ms;
    return std::chrono::steady_clock::time_point{} + std::chrono::milliseconds(ms);
  };
  int next_ms = 0;
  std::optional<int> published_ms;
  BenchConfig config{{PlannerId::ompl_rrtconnect, 3, 1.1, 0.05, true, 0.3, 20, {1000, {}, {}}},
                     7, 1, {}, {}, {}};
  imp::Scene<2> scene{"open", {{0, 0}, {10, 10}}, {1, 5}, {9, 5}, {}};
  imp::CollisionChecker<2> checker{scene};
  detail::PlanningClock clock{now};
  std::ostringstream out;
  CsvLogger csv{out};
  detail::BenchmarkControl<2> control{config, scene, checker, clock, csv};
  std::mt19937_64 rng{7};
  std::optional<detail::BenchmarkRRTConnect> planner;

  RunResult run(int setup_ms = 0) {
    clock.resume();
    auto si = imp::ompl_adapters::makeSpaceInformation(scene, checker);
    planner.emplace(si);
    EXPECT_EQ(planner->storedNodeCount(), 0u);
    next_ms += setup_ms;
    PlannerContext<2> ctx{scene, config.options, config.seed, rng, checker, control, nullptr};
    planner->execute(ctx);
    auto result = control.complete();
    EXPECT_FALSE(planner->getIntermediateStates());
    EXPECT_EQ(planner->getRange(), config.options.eta);
    EXPECT_FALSE(result.progress.iterations);
    ob::PlannerData data(si);
    planner->getPlannerData(data);
    EXPECT_EQ(planner->storedNodeCount(), data.numVertices());
    EXPECT_EQ(result.progress.tree_size, data.numVertices());
    EXPECT_EQ(result.collision_checks, checker.stateChecks() + checker.motionChecks());
    return result;
  }

  void checkExact(const RunResult& result) {
    EXPECT_EQ(result.reason, StopReason::planner_finished);
    ASSERT_TRUE(result.first_solution_ms);
    ASSERT_TRUE(published_ms);
    EXPECT_LT(*result.first_solution_ms, *published_ms);
    EXPECT_LE(*published_ms, result.elapsed_ms);
    const auto& problem = planner->getProblemDefinition();
    ASSERT_TRUE(problem->hasExactSolution());
    auto path = std::dynamic_pointer_cast<ompl::geometric::PathGeometric>(problem->getSolutionPath());
    ASSERT_TRUE(path);
    std::vector<imp::State<2>> points;
    for (const auto* s : path->getStates()) points.push_back(imp::ompl_adapters::fromOmpl<2>(s));
    ASSERT_FALSE(points.empty());
    EXPECT_EQ(points.front(), scene.start);
    EXPECT_EQ(points.back(), scene.goal);
    imp::CollisionChecker<2> oracle(scene);
    for (std::size_t i = 1; i < points.size(); ++i)
      EXPECT_TRUE(oracle.isMotionValid(points[i - 1], points[i]));
    const auto metrics = imp::pathMetrics<2>(points, [&](const auto& q) { return oracle.clearance(q); },
                                             config.options.clearance_step);
    ASSERT_TRUE(result.best);
    EXPECT_EQ(result.best->length, metrics.length);
    EXPECT_EQ(result.best->clearance, metrics.clearance);
    EXPECT_EQ(result.best->smoothness, metrics.smoothness);
    EXPECT_GT(checker.stateChecks(), 0u);
    EXPECT_GT(checker.motionChecks(), 0u);
  }
};

TEST_F(OmplRRTConnect, ConfirmsConnectionBeforePublishingTheExactPath) {
  checkExact(run());
}

TEST_F(OmplRRTConnect, PreservesOriginalPathWhenStartEqualsGoal) {
  scene.goal = scene.start;
  checkExact(run());
}

TEST_F(OmplRRTConnect, ExactNarrowPassageUsesSharedMetricsOnValidEdges) {
  scene = imp::Scene<2>::load(
      (std::filesystem::path(IMP_TEST_DATA_DIR) / "../../scenes/tune/c2_w06_tune.scene").string());
  config.options.limits.time_ms = 20000;
  checkExact(run());
}

TEST_F(OmplRRTConnect, ExpiredSetupBudgetStopsAtFirstPollWithRequestedRange) {
  config.options.limits.time_ms = 10;
  config.options.eta = std::numeric_limits<double>::epsilon() / 2;
  const auto result = run(12);
  EXPECT_GE(result.elapsed_ms, 12);
  EXPECT_EQ(result.reason, StopReason::time_limit);
  EXPECT_FALSE(result.best);
  EXPECT_FALSE(result.first_solution_ms);
  EXPECT_FALSE(planner->getProblemDefinition()->hasSolution());
  EXPECT_EQ(checker.motionChecks(), 0u);
}

TEST_F(OmplRRTConnect, ApproximatePathAtTimeoutHasNoExactMeasurements) {
  scene.boxes = {{{4, 0}, {6, 10}}};
  config.options.limits.time_ms = 80;
  const auto result = run();
  ASSERT_TRUE(planner->getProblemDefinition()->hasApproximateSolution());
  EXPECT_EQ(result.reason, StopReason::time_limit);
  EXPECT_FALSE(result.best);
  EXPECT_FALSE(result.first_solution_ms);
  EXPECT_GT(checker.motionChecks(), 0u);
}

TEST_F(OmplRRTConnect, ExcludesFinalMeasurementOverheadFromClockAndCounters) {
  class PauseSpyControl final : public RunControl {
   public:
    PauseSpyControl(double budget_ms, imp::CollisionChecker<2>& checker)
        : budget_ms_(budget_ms), checker_(checker) {}

    double elapsedMs() const override {
      if (!paused_) elapsed_ms_ += 1.0;
      return elapsed_ms_;
    }
    std::optional<StopReason> beforeIteration(std::uint64_t) const override {
      ADD_FAILURE() << "OMPL adapter should not call beforeIteration";
      return std::nullopt;
    }
    std::optional<StopReason> beforeValidation() const override {
      if (elapsedMs() >= budget_ms_) return StopReason::time_limit;
      return std::nullopt;
    }
    bool logDue() const override { return false; }
    void report(Progress, const MeasureBest&) override {
      ADD_FAILURE() << "OMPL adapter must not call report";
    }
    void finish(StopReason, Progress, const MeasureBest&, std::optional<double>) override {
      ADD_FAILURE() << "OMPL adapter must use finishMeasured";
    }
    void finishMeasured(StopReason reason, const MeasureProgress& measure_progress,
                        const MeasureBest& measure_best,
                        std::optional<double> first_solution_ms) override {
      ++finish_measured_calls;
      paused_ = true;
      frozen_ms = elapsed_ms_;
      const auto state_before = checker_.stateChecks();
      const auto motion_before = checker_.motionChecks();
      // Paused clock must stay frozen while final measurement callbacks run
      progress = measure_progress();
      EXPECT_EQ(checker_.stateChecks(), state_before);
      EXPECT_EQ(checker_.motionChecks(), motion_before);
      best = measure_best();
      EXPECT_EQ(checker_.stateChecks(), state_before);
      EXPECT_EQ(checker_.motionChecks(), motion_before);
      EXPECT_EQ(elapsedMs(), frozen_ms);
      stop_reason = reason;
      first_ms = first_solution_ms;
    }

    int finish_measured_calls = 0;
    double frozen_ms = 0;
    StopReason stop_reason = StopReason::time_limit;
    Progress progress{};
    std::optional<PathQuality> best;
    std::optional<double> first_ms;

   private:
    double budget_ms_;
    imp::CollisionChecker<2>& checker_;
    mutable double elapsed_ms_ = 0;
    bool paused_ = false;
  };

  config.options.clearance_step = 0.05;
  auto si = imp::ompl_adapters::makeSpaceInformation(scene, checker);
  detail::BenchmarkRRTConnect local_planner(si);
  PauseSpyControl spy(*config.options.limits.time_ms, checker);
  PlannerContext<2> ctx{scene, config.options, config.seed, rng, checker, spy, nullptr};
  local_planner.execute(ctx);

  EXPECT_EQ(spy.finish_measured_calls, 1);
  EXPECT_EQ(spy.stop_reason, StopReason::planner_finished);
  ASSERT_TRUE(spy.best);
  ASSERT_TRUE(spy.first_ms);
  EXPECT_LE(*spy.first_ms, spy.frozen_ms);
  EXPECT_FALSE(spy.progress.iterations);
  EXPECT_EQ(spy.progress.tree_size, local_planner.storedNodeCount());
}

template <int D>
void verifyExactDimension(const std::filesystem::path& scene_path, double eta) {
  const auto scene = imp::Scene<D>::load(scene_path.string());
  imp::CollisionChecker<D> checker(scene);
  int next_ms = 0;
  std::optional<int> published_ms;
  std::optional<detail::BenchmarkRRTConnect> planner;
  Now now = [&] {
    const auto ms = next_ms++;
    if (!published_ms && planner && planner->getProblemDefinition() &&
        planner->getProblemDefinition()->hasExactSolution()) {
      published_ms = ms;
    }
    return std::chrono::steady_clock::time_point{} + std::chrono::milliseconds(ms);
  };
  BenchConfig config{{PlannerId::ompl_rrtconnect, eta, 1.1, 0.05, true, eta / 10.0, 20, {5000, {}, {}}},
                     7, 1, scene_path, {}, {}};
  detail::PlanningClock clock(now);
  std::ostringstream out;
  CsvLogger csv(out);
  detail::BenchmarkControl<D> control(config, scene, checker, clock, csv);
  std::mt19937_64 rng(7);

  clock.resume();
  auto si = imp::ompl_adapters::makeSpaceInformation(scene, checker);
  planner.emplace(si);
  PlannerContext<D> ctx{scene, config.options, config.seed, rng, checker, control, nullptr};
  planner->execute(ctx);
  const auto result = control.complete();

  EXPECT_EQ(result.reason, StopReason::planner_finished);
  EXPECT_FALSE(planner->getIntermediateStates());
  EXPECT_EQ(planner->getRange(), eta);
  EXPECT_FALSE(result.progress.iterations);
  ASSERT_TRUE(result.first_solution_ms);
  ASSERT_TRUE(published_ms);
  EXPECT_LT(*result.first_solution_ms, *published_ms);
  EXPECT_LE(*published_ms, result.elapsed_ms);

  ob::PlannerData data(si);
  planner->getPlannerData(data);
  EXPECT_EQ(planner->storedNodeCount(), data.numVertices());
  EXPECT_EQ(result.progress.tree_size, data.numVertices());
  EXPECT_EQ(result.collision_checks, checker.stateChecks() + checker.motionChecks());
  EXPECT_GT(checker.stateChecks(), 0u);
  EXPECT_GT(checker.motionChecks(), 0u);

  const auto& problem = planner->getProblemDefinition();
  ASSERT_TRUE(problem->hasExactSolution());
  auto path = std::dynamic_pointer_cast<ompl::geometric::PathGeometric>(problem->getSolutionPath());
  ASSERT_TRUE(path);
  std::vector<imp::State<D>> points;
  for (const auto* s : path->getStates()) points.push_back(imp::ompl_adapters::fromOmpl<D>(s));
  ASSERT_FALSE(points.empty());
  EXPECT_EQ(points.front(), scene.start);
  EXPECT_EQ(points.back(), scene.goal);
  imp::CollisionChecker<D> oracle(scene);
  for (std::size_t i = 1; i < points.size(); ++i)
    EXPECT_TRUE(oracle.isMotionValid(points[i - 1], points[i]));
  const auto metrics = imp::pathMetrics<D>(
      points, [&](const auto& q) { return oracle.clearance(q); }, config.options.clearance_step);
  ASSERT_TRUE(result.best);
  EXPECT_EQ(result.best->length, metrics.length);
  EXPECT_EQ(result.best->clearance, metrics.clearance);
  EXPECT_EQ(result.best->smoothness, metrics.smoothness);
}

TEST_F(OmplRRTConnect, SolvesThreeAndFourDimensionalScenesWithValidPathsAndMetrics) {
  verifyExactDimension<3>(std::filesystem::path(IMP_TEST_DATA_DIR) / "example_3d.scene", 2.0);
  verifyExactDimension<4>(std::filesystem::path(IMP_TEST_DATA_DIR) / "example_4d.scene", 0.5);
}

TEST(OmplSeedMapping, MapsZeroToPrimeAndKeepsPositiveSeedsDistinct) {
  EXPECT_EQ(effectiveOmplSeed(0u), 1'000'003u);
  EXPECT_EQ(effectiveOmplSeed(1u), 1u);
  EXPECT_EQ(effectiveOmplSeed(49u), 49u);
  EXPECT_EQ(effectiveOmplSeed(1'000'003u), 1'000'003u);
  EXPECT_EQ(effectiveOmplSeed(std::numeric_limits<std::uint32_t>::max()),
            std::numeric_limits<std::uint32_t>::max());
  std::set<std::uint32_t> experiment_seeds;
  for (std::uint32_t seed = 0; seed < 50; ++seed) {
    experiment_seeds.insert(effectiveOmplSeed(seed));
  }
  EXPECT_EQ(experiment_seeds.size(), 50u);
}

static_assert(std::is_same_v<decltype(&executeOmplRRTConnect<2>), ExecutePlanner<2>>);
static_assert(std::is_same_v<decltype(&executeOmplRRTConnect<3>), ExecutePlanner<3>>);
static_assert(std::is_same_v<decltype(&executeOmplRRTConnect<4>), ExecutePlanner<4>>);

template <int D>
void executeWithoutReseed(PlannerContext<D>& ctx) {
  auto si = imp::ompl_adapters::makeSpaceInformation(ctx.scene, ctx.checker);
  detail::BenchmarkRRTConnect planner(si);
  planner.execute(ctx);
}

TEST_F(OmplRRTConnect, SerializesEffectiveSeedMetadataThroughRunnerWithoutReseeding) {
  const ExecutePlanner<2> entry2 = executeOmplRRTConnect<2>;
  const ExecutePlanner<3> entry3 = executeOmplRRTConnect<3>;
  const ExecutePlanner<4> entry4 = executeOmplRRTConnect<4>;
  EXPECT_NE(entry2, nullptr);
  EXPECT_NE(entry3, nullptr);
  EXPECT_NE(entry4, nullptr);

  namespace fs = std::filesystem;
  auto pattern = (fs::temp_directory_path() / "imp-ompl-entry-XXXXXX").string();
  ASSERT_NE(::mkdtemp(pattern.data()), nullptr);
  const fs::path dir = pattern;
  struct Cleanup {
    fs::path path;
    ~Cleanup() { std::error_code ec; fs::remove_all(path, ec); }
  } cleanup{dir};

  // Verifies runner integration and metadata only, BenchCli.ompl_exact covers per-process seeding
  const Backends backends{
      [](PlannerId id) -> ExecutePlanner<2> {
        return id == PlannerId::ompl_rrtconnect ? executeWithoutReseed<2> : nullptr;
      },
      [](PlannerId id) -> ExecutePlanner<3> {
        return id == PlannerId::ompl_rrtconnect ? executeWithoutReseed<3> : nullptr;
      },
      [](PlannerId id) -> ExecutePlanner<4> {
        return id == PlannerId::ompl_rrtconnect ? executeWithoutReseed<4> : nullptr;
      }};

  const std::pair<const char*, double> cases[] = {
      {"example_2d.scene", 3.0},
      {"example_3d.scene", 2.0},
      {"example_4d.scene", 0.5},
  };
  for (const auto& [scene_name, eta] : cases) {
    const fs::path csv_path = dir / (std::string(scene_name) + ".csv");
    fs::path meta_path = csv_path;
    meta_path.replace_extension(".meta");
    BenchConfig config{{PlannerId::ompl_rrtconnect, eta, 1.1, 0.05, true, eta / 10.0, 20.0,
                        {1000.0, {}, {}}},
                       0u, 1u, fs::path(IMP_TEST_DATA_DIR) / scene_name, csv_path, {}};
    const auto result = runBenchmark(config, backends);
    EXPECT_EQ(result.reason, StopReason::planner_finished);
    ASSERT_TRUE(result.best);
    ASSERT_TRUE(result.first_solution_ms);
    EXPECT_LE(*result.first_solution_ms, result.elapsed_ms);
    EXPECT_FALSE(result.progress.iterations);
    EXPECT_TRUE(result.progress.tree_size.has_value());
    EXPECT_GT(*result.progress.tree_size, 0u);
    EXPECT_GT(result.collision_checks, 0u);

    std::ifstream meta_in(meta_path);
    ASSERT_TRUE(meta_in.is_open());
    std::string meta_text((std::istreambuf_iterator<char>(meta_in)),
                          std::istreambuf_iterator<char>());
    EXPECT_NE(meta_text.find("seed=0\n"), std::string::npos);
    EXPECT_NE(meta_text.find("ompl_seed=1000003\n"), std::string::npos);
    EXPECT_NE(meta_text.find("stop_reason=planner_finished\n"), std::string::npos);
    EXPECT_EQ(meta_text.find("gamma_factor="), std::string::npos);
  }
}
}  // namespace
