#include "imp/bench_run.hpp"

#include <gtest/gtest.h>

#include <iterator>
#include <string>
#include <vector>

namespace {
using namespace imp::bench;
namespace fs = std::filesystem;
using Ms = std::chrono::milliseconds;

template <int D>
thread_local std::function<void(PlannerContext<D>&)> scenario;

template <int D>
ExecutePlanner<D> selectScenario(PlannerId) {
  return [](PlannerContext<D>& ctx) { scenario<D>(ctx); };
}

std::optional<PathQuality> noPath() { return std::nullopt; }
std::optional<PathQuality> solved() { return PathQuality{10, 1, 0}; }

template <int D>
void finishEmpty(PlannerContext<D>& ctx) {
  ctx.control.finish(StopReason::planner_finished, {0, 1}, noPath, std::nullopt);
}

std::string contents(const fs::path& file) {
  std::ifstream in(file);
  if (!in) throw std::runtime_error("Missing test output: " + file.string());
  return {std::istreambuf_iterator<char>(in), std::istreambuf_iterator<char>()};
}

// Test scene identifiers contain no CSV metacharacters
using Fields = std::vector<std::string>;
std::vector<Fields> records(const fs::path& file) {
  std::istringstream csv(contents(file));
  std::vector<Fields> rows;
  std::string line;
  std::getline(csv, line);
  while (std::getline(csv, line)) {
    Fields fields;
    std::size_t start = 0;
    for (;;) {
      const auto end = line.find(',', start);
      fields.push_back(line.substr(start, end - start));
      if (end == std::string::npos) break;
      start = end + 1;
    }
    if (fields.size() != 13) throw std::runtime_error("Malformed benchmark CSV row");
    rows.push_back(std::move(fields));
  }
  return rows;
}

Metadata readMeta(const fs::path& file) {
  std::istringstream in(contents(file));
  Metadata result;
  for (std::string line; std::getline(in, line); ) {
    const auto equal = line.find('=');
    if (equal == std::string::npos) throw std::runtime_error("Malformed metadata");
    result.emplace(line.substr(0, equal), line.substr(equal + 1));
  }
  return result;
}

class BenchRun : public ::testing::Test {
 protected:
  void SetUp() override {
    auto pattern = (fs::temp_directory_path() / "imp-bench-test-XXXXXX").string();
    ASSERT_NE(::mkdtemp(pattern.data()), nullptr);
    dir = pattern;
    c.csv_file = dir / "nested/run.csv";
    meta = dir / "nested/run.meta";
    scenario<2> = finishEmpty<2>;
    scenario<3> = finishEmpty<3>;
    scenario<4> = finishEmpty<4>;
  }
  void TearDown() override {
    scenario<2> = {};
    scenario<3> = {};
    scenario<4> = {};
    if (!dir.empty()) fs::remove_all(dir);
  }
  RunResult run() { return runBenchmark(c, backends, [&] { return time; }); }
  fs::path dir, meta;
  BenchConfig c{{PlannerId::rrt_star, 2, 1.1, 0.05, true, 0.2, 20, {100, {}, {}}},
                7, 13, IMP_TEST_DATA_DIR "/example_2d.scene", {}, {}};
  Backends backends{selectScenario<2>, selectScenario<3>, selectScenario<4>};
  std::chrono::steady_clock::time_point time{};
};

TEST_F(BenchRun, LogsActualObservationsAndMeasuresOutsidePlanningTime) {
  c.dump_file = dir / "demo/tree.txt";
  scenario<2> = [&](auto& ctx) {
    EXPECT_EQ(ctx.checker.stateChecks(), 0u);
    EXPECT_EQ(ctx.checker.motionChecks(), 0u);
    EXPECT_EQ(ctx.rng(), std::mt19937_64(ctx.seed)());
    ASSERT_NE(ctx.tree_events, nullptr);
    ctx.tree_events->add(0, 0, -1, ctx.scene.start);
    EXPECT_TRUE(ctx.checker.isValid(ctx.scene.goal));
    EXPECT_FALSE(ctx.checker.isMotionValid(ctx.scene.start, ctx.scene.goal));
    time += Ms(43);
    ASSERT_TRUE(ctx.control.logDue());
    ctx.control.report({2, 3}, [&] {
      time += Ms(400);
      EXPECT_EQ(ctx.control.elapsedMs(), 43);
      return noPath();
    });
    time += Ms(16);
    EXPECT_FALSE(ctx.control.logDue());
    time += Ms(1);
    EXPECT_TRUE(ctx.control.logDue());
    ctx.tree_events->rewire(3, 2, 0);
    ctx.tree_events->best(3, 10);
    ctx.control.report({3, 4}, solved);
    ctx.control.finish(StopReason::planner_finished, {3, 4}, [&] {
      time += Ms(300);
      return solved();
    }, 59);
    EXPECT_EQ(ctx.control.elapsedMs(), 60);
  };
  const auto result = run();
  ASSERT_TRUE(result.best);
  EXPECT_EQ(result.best->length, 10);
  EXPECT_EQ(result.first_solution_ms, 59);
  EXPECT_EQ(result.elapsed_ms, 60);
  EXPECT_EQ(result.collision_checks, 2u);
  const auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 2u);
  EXPECT_EQ(rows[0], (Fields{"rrt_star","example_2d","2","7","13","2","43","inf","","","2","3",""}));
  EXPECT_EQ(rows[1][6], "60");
  EXPECT_EQ(rows[1][7], "10");
  EXPECT_GT(std::stoull(rows[1][12]), 0u);
  const auto m = readMeta(meta);
  EXPECT_EQ(m.at("planner"), rows[1][0]);
  EXPECT_EQ(m.at("scene_id"), rows[1][1]);
  EXPECT_EQ(m.at("dim"), rows[1][2]);
  EXPECT_EQ(m.at("seed"), rows[1][3]);
  EXPECT_EQ(m.at("run_id"), rows[1][4]);
  EXPECT_EQ(m.at("elapsed_ms"), rows[1][6]);
  EXPECT_EQ(m.at("first_solution_ms"), "59");
  EXPECT_EQ(m.at("stop_reason"), "planner_finished");
  EXPECT_EQ(m.at("max_time_ms"), "100");
  EXPECT_EQ(m.at("max_iterations"), "");
  EXPECT_EQ(m.at("eta"), "2");
  EXPECT_EQ(std::stod(m.at("clearance_step")), c.options.clearance_step);
  EXPECT_EQ(std::stod(m.at("goal_bias")), c.options.goal_bias);
  EXPECT_EQ(std::stod(m.at("gamma_factor")), c.options.gamma_factor);
  EXPECT_EQ(m.at("rewire"), "true");
  EXPECT_EQ(contents(*c.dump_file), "0 add 0 -1 5 5\n3 rewire 2 0\n3 best 10\n");
}

TEST_F(BenchRun, PreservesDifferentStatesAtSameTimestamp) {
  scenario<2> = [&](auto& ctx) {
    time += Ms(20);
    ctx.control.report({1, 2}, noPath);
    ctx.control.finish(StopReason::planner_finished, {1, 2}, solved, 20);
  };
  run();
  const auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 2u);
  EXPECT_EQ(rows[0][6], rows[1][6]);
  EXPECT_EQ(rows[0][7], "inf");
  EXPECT_EQ(rows[1][7], "10");
}

TEST_F(BenchRun, KeepsNextGridPointWhenTheDivisionRoundsUp) {
  c.options.log_interval_ms = std::nextafter(26.0 / 17, 2.0);
  scenario<2> = [&](auto& ctx) {
    time += Ms(26);
    ctx.control.report({1, 2}, noPath);
    EXPECT_FALSE(ctx.control.logDue());
    // Tick 17 is just above 26 ms and must be due at the next clock step
    time += std::chrono::nanoseconds(1);
    EXPECT_TRUE(ctx.control.logDue());
    ctx.control.report({2, 3}, noPath);
    time += Ms(1);
    ctx.control.finish(StopReason::planner_finished, {3, 4}, noPath, {});
  };
  run();
  const auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 3u);
  EXPECT_EQ(rows[1][5], "2");
}

TEST_F(BenchRun, CsvWriteLatencyIsExcludedFromTheTimeLimit) {
  struct SlowSink : std::stringbuf {
    explicit SlowSink(std::chrono::steady_clock::time_point& time) : time(time) {}
    std::streamsize xsputn(const char* s, std::streamsize n) override {
      time += Ms(250);
      return std::stringbuf::xsputn(s, n);
    }
    std::chrono::steady_clock::time_point& time;
  } sink(time);
  std::ostream out(&sink);
  CsvLogger csv(out);
  Now now = [&] { return time; };
  detail::PlanningClock clock(now);
  const auto scene = imp::Scene<2>::load(c.scene_file.string());
  imp::CollisionChecker<2> checker(scene);
  detail::BenchmarkControl<2> control(c, scene, checker, clock, csv);
  clock.resume();
  time += Ms(20);
  control.report({1, 2}, noPath);
  time += Ms(20);
  control.report({2, 3}, noPath);
  EXPECT_NE(sink.str().find("rrt_star,example_2d"), std::string::npos);
  EXPECT_EQ(control.elapsedMs(), 40);
  EXPECT_FALSE(control.beforeValidation());
  time += Ms(60);
  EXPECT_EQ(control.beforeValidation(), StopReason::time_limit);
}

TEST_F(BenchRun, HandlesThreeAndFourDimensionalShortUnsolvedRuns) {
  const auto check = [](auto& ctx) {
    EXPECT_EQ(ctx.tree_events, nullptr);
    EXPECT_EQ(ctx.checker.stateChecks(), 0u);
    finishEmpty(ctx);
  };
  scenario<3> = check;
  scenario<4> = check;
  for (int dim : {3, 4}) {
    const auto id = "example_" + std::to_string(dim) + "d";
    c.scene_file = fs::path(IMP_TEST_DATA_DIR) / (id + ".scene");
    c.csv_file = dir / (id + ".csv");
    const auto result = run();
    EXPECT_FALSE(result.best);
    const auto rows = records(c.csv_file);
    ASSERT_EQ(rows.size(), 1u);
    EXPECT_EQ(rows[0][1], id);
    EXPECT_EQ(rows[0][2], std::to_string(dim));
    EXPECT_EQ(rows[0][6], "0");
    EXPECT_EQ(rows[0][7], "inf");
    EXPECT_EQ(rows[0][10], "0");
  }
}

TEST_F(BenchRun, IterationBudgetCountsCompletedIterationsOnly) {
  c.options.limits = {{}, 1, {}};
  scenario<2> = [&](auto& ctx) {
    time += Ms(1000);
    EXPECT_FALSE(ctx.control.beforeIteration(0));
    ASSERT_TRUE(ctx.checker.isValid(ctx.scene.start));
    EXPECT_FALSE(ctx.control.beforeValidation());
    ASSERT_EQ(ctx.control.beforeIteration(1), StopReason::iteration_limit);
    ctx.control.finish(StopReason::iteration_limit, {1,1}, noPath, {});
  };
  EXPECT_EQ(run().reason, StopReason::iteration_limit);
}

TEST_F(BenchRun, CollisionCapAppliesBetweenQueriesInOneIteration) {
  c.options.limits = {{}, {}, 1};
  scenario<2> = [&](auto& ctx) {
    EXPECT_FALSE(ctx.control.beforeIteration(200));
    for (int attempt = 0; attempt < 3; ++attempt) {
      if (ctx.control.beforeValidation()) break;
      EXPECT_TRUE(ctx.checker.isValid(ctx.scene.goal));
    }
    EXPECT_EQ(ctx.control.beforeIteration(0), StopReason::check_limit);
    ctx.control.finish(StopReason::check_limit, {0,1}, noPath, {});
  };
  EXPECT_EQ(run().collision_checks, 1u);
}

TEST_F(BenchRun, TimeOnlyBudgetReportsCooperativeOvershoot) {
  scenario<2> = [&](auto& ctx) {
    EXPECT_FALSE(ctx.control.beforeIteration(500));
    time += Ms(106);
    EXPECT_EQ(ctx.control.beforeValidation(), StopReason::time_limit);
    ctx.control.finish(StopReason::time_limit, {500,1}, noPath, {});
  };
  EXPECT_EQ(run().elapsed_ms, 106);
}

TEST_F(BenchRun, StopPriorityIsTimeThenChecksThenIterations) {
  c.options.limits = {10, 2, 1};
  scenario<2> = [&](auto& ctx) {
    EXPECT_EQ(ctx.control.beforeIteration(2), StopReason::iteration_limit);
    EXPECT_FALSE(ctx.control.beforeValidation());
    ctx.checker.isValid(ctx.scene.start);
    EXPECT_EQ(ctx.control.beforeIteration(2), StopReason::check_limit);
    time += Ms(10);
    EXPECT_EQ(ctx.control.beforeIteration(2), StopReason::time_limit);
    ctx.control.finish(StopReason::time_limit, {2,1}, noPath, {});
  };
  EXPECT_EQ(run().reason, StopReason::time_limit);
}

TEST_F(BenchRun, ReplaysOnlyKnownOmplPathAndActualFinalCounters) {
  c.options.planner = PlannerId::ompl_rrtconnect;
  scenario<2> = [&](auto& ctx) {
    ctx.checker.isValid(ctx.scene.start);
    time += Ms(45);
    ctx.control.finish(StopReason::planner_finished, {{}, 9}, solved, 37);
  };
  run();
  const auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 3u);
  EXPECT_EQ(rows[0], (Fields{"ompl_rrtconnect","example_2d","2","7","13","","20","inf","","","","",""}));
  EXPECT_EQ(rows[1], (Fields{"ompl_rrtconnect","example_2d","2","7","13","","40","10","1","0","","",""}));
  EXPECT_EQ(rows[2][6], "45");
  EXPECT_EQ(rows[2][10], "1");
  EXPECT_EQ(rows[2][11], "9");
  EXPECT_EQ(readMeta(meta).count("gamma_factor"), 0u);
}

TEST_F(BenchRun, OmplStopsAtActualSolveReturnIncludingUnsolvedGridBoundary) {
  c.options.planner = PlannerId::ompl_rrtconnect;
  scenario<2> = [&](auto& ctx) {
    time += Ms(37);
    ctx.control.finish(StopReason::planner_finished, {}, solved, 37);
  };
  run();
  auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 2u);
  EXPECT_EQ(rows[1][6], "37");
  c.csv_file = dir / "unsolved.csv";
  scenario<2> = [&](auto& ctx) {
    time += Ms(40);
    ctx.control.finish(StopReason::planner_finished, {}, noPath, {});
  };
  run();
  rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 2u);
  EXPECT_EQ(rows[1][6], "40");
  EXPECT_EQ(rows[1][7], "inf");
  EXPECT_TRUE(rows[0][10].empty());
  EXPECT_EQ(rows[1][10], "0");
}

TEST_F(BenchRun, ValidatesSceneBeforeSelectingBackendOrPreparingOutputs) {
  backends.select2 = nullptr;
  c.scene_file = dir / "bad.scene";
  for (const char* endpoint : {"start", "goal"}) {
    std::ofstream(c.scene_file) << "dim 2\nbounds 0 0 10 10\nbox 4 4 6 6\n"
        << (std::string(endpoint) == "start" ? "start 4 5\ngoal 9 9\n" : "start 0 0\ngoal 5 6\n");
    try {
      run();
      FAIL() << "Expected preflight error";
    } catch (const std::invalid_argument& error) {
      EXPECT_NE(std::string(error.what()).find(endpoint), std::string::npos);
    }
  }
  std::ofstream(c.scene_file) << "dim 5\n";
  EXPECT_THROW(run(), std::invalid_argument);
  std::ofstream(c.scene_file) << "dim 2\n";
  EXPECT_THROW(run(), imp::SceneError);
  c.scene_file = IMP_TEST_DATA_DIR "/example_2d.scene";
  EXPECT_THROW(run(), BackendUnavailable);
  backends.select2 = [](PlannerId) -> ExecutePlanner<2> { return nullptr; };
  EXPECT_THROW(run(), BackendUnavailable);
  EXPECT_FALSE(fs::exists(c.csv_file.parent_path()));
}

TEST_F(BenchRun, OmplRequiresAnObservedTimeForAnExactSolution) {
  c.options.planner = PlannerId::ompl_rrtconnect;
  for (std::optional<double> first : {std::optional<double>{}, std::optional<double>{21}}) {
    scenario<2> = [&](auto& ctx) {
      time += Ms(20);
      ctx.control.finish(StopReason::planner_finished, {}, solved, first);
    };
    EXPECT_THROW(run(), std::logic_error);
    EXPECT_FALSE(fs::exists(c.csv_file));
  }
}

TEST_F(BenchRun, FailureMissingOrDuplicateFinishCannotPublishResults) {
  scenario<2> = [](auto&) {};
  EXPECT_THROW(run(), std::logic_error);
  scenario<2> = [](auto& ctx) {
    finishEmpty(ctx);
    EXPECT_THROW(finishEmpty(ctx), std::logic_error);
  };
  EXPECT_THROW(run(), std::logic_error);
  scenario<2> = [](auto& ctx) {
    finishEmpty(ctx);
    throw std::runtime_error("backend failed");
  };
  EXPECT_THROW(run(), std::runtime_error);
  EXPECT_TRUE(fs::is_empty(c.csv_file.parent_path()));
}

TEST_F(BenchRun, RejectsFinishCalledFromInsideMetricCallback) {
  scenario<2> = [&](auto& ctx) {
    ctx.control.finish(StopReason::planner_finished, {0, 1}, [&] {
      try {
        finishEmpty(ctx);
      } catch (const std::logic_error&) {
        // The backend must not be able to hide a nested finish by catching the error
      }
      return noPath();
    }, {});
  };
  EXPECT_THROW(run(), std::logic_error);
  EXPECT_FALSE(fs::exists(c.csv_file));
}

TEST_F(BenchRun, RejectsFinalResultThatContradictsAnyObservedSolution) {
  for (const auto first : {std::optional<double>{}, std::optional<double>{39},
                           std::optional<double>{61}}) {
    time = {};
    c.csv_file = fs::path(dir) / (first ? std::to_string(*first) + ".csv" : "lost.csv");
    scenario<2> = [&](auto& ctx) {
      time += Ms(40);
      ctx.control.report({1, 2}, noPath);
      time += Ms(20);
      ctx.control.report({2, 3}, solved);
      time += Ms(20);
      ctx.control.report({3, 4}, solved);
      time += Ms(20);
      ctx.control.finish(StopReason::planner_finished, {4, 5},
                         first ? solved : noPath, first);
    };
    EXPECT_THROW(run(), std::logic_error);
    EXPECT_FALSE(fs::exists(c.csv_file));
  }
}

TEST_F(BenchRun, DetectsChangedCounterCategoriesEvenWhenTotalIsUnchanged) {
  scenario<2> = [&](auto& ctx) {
    ctx.checker.isValid(ctx.scene.start);
    ctx.control.finish(StopReason::planner_finished, {0, 1}, [&] {
      ctx.checker.resetCounters();
      ctx.checker.isMotionValid(ctx.scene.start, ctx.scene.start);
      return noPath();
    }, {});
  };
  EXPECT_THROW(run(), std::logic_error);
  EXPECT_FALSE(fs::exists(c.csv_file));
}

TEST_F(BenchRun, RejectsCounterPollutionAndResumesClockAfterCallbackException) {
  scenario<2> = [&](auto& ctx) {
    time += Ms(20);
    EXPECT_THROW(ctx.control.report({1,1}, [&]() -> std::optional<PathQuality> {
      time += Ms(500);
      throw std::runtime_error("metric failed");
    }), std::runtime_error);
    time += Ms(5);
    EXPECT_EQ(ctx.control.elapsedMs(), 25);
  };
  EXPECT_THROW(run(), std::logic_error);
  scenario<2> = [](auto& ctx) {
    ctx.control.finish(StopReason::planner_finished, {0,1}, [&] {
      ctx.checker.isValid(ctx.scene.start);
      return noPath();
    }, {});
  };
  EXPECT_THROW(run(), std::logic_error);
  EXPECT_TRUE(fs::is_empty(c.csv_file.parent_path()));
}

TEST_F(BenchRun, RejectsAliasedOutputPathsAndExistingCompletionMarkers) {
  fs::create_directories(c.csv_file.parent_path());
  c.dump_file = c.csv_file.parent_path() / "./run.meta";
  EXPECT_THROW(run(), std::invalid_argument);
  c.dump_file = dir / "alias";
  fs::create_symlink(c.scene_file, *c.dump_file);
  EXPECT_THROW(run(), std::invalid_argument);
  c.scene_file = dir / "local.scene";
  fs::copy_file(IMP_TEST_DATA_DIR "/example_2d.scene", c.scene_file);
  c.dump_file = dir / "hardlink";
  fs::create_hard_link(c.scene_file, *c.dump_file);
  EXPECT_THROW(run(), std::invalid_argument);
  c.dump_file = c.csv_file / "tree";
  EXPECT_THROW(run(), std::invalid_argument);
  EXPECT_FALSE(fs::exists(c.csv_file));
  c.dump_file.reset();
  std::ofstream(c.csv_file) << "previous run";
  EXPECT_THROW(run(), std::runtime_error);
  EXPECT_EQ(contents(c.csv_file), "previous run");
}

TEST_F(BenchRun, LatePublicationErrorLeavesRetryableSidecarAndNoCsv) {
  c.dump_file = dir / "tree";
  scenario<2> = [&](auto& ctx) {
    finishEmpty(ctx);
    // Force dump rename to fail after metadata publication
    for (const auto& entry : fs::directory_iterator(dir))
      if (entry.path().filename().string().find("tree.tmp.") == 0) fs::remove(entry.path());
  };
  EXPECT_THROW(run(), fs::filesystem_error);
  EXPECT_TRUE(fs::exists(meta));
  EXPECT_FALSE(fs::exists(c.csv_file));
  std::ofstream(meta) << "incomplete";
  scenario<2> = finishEmpty<2>;
  EXPECT_NO_THROW(run());
  EXPECT_EQ(readMeta(meta).at("seed"), "7");
  EXPECT_TRUE(fs::exists(c.csv_file));
  EXPECT_TRUE(fs::exists(*c.dump_file));
}

TEST_F(BenchRun, RejectsUnwritableOutputDirectoryAndInvalidOptions) {
  std::ofstream(dir / "file") << "occupied";
  c.csv_file = dir / "file/out.csv";
  EXPECT_THROW(run(), std::runtime_error);
  c.csv_file = dir / "unused.csv";
  c.options.limits = {};
  EXPECT_THROW(run(), std::invalid_argument);
  c.options.limits.iterations = 1;
  c.options.log_interval_ms = 0;
  EXPECT_THROW(run(), std::invalid_argument);
  EXPECT_FALSE(fs::exists(c.csv_file));
}
}  // namespace
