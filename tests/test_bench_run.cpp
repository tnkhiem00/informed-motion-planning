#include "imp/bench_run.hpp"

#include <gtest/gtest.h>

#include <iterator>
#include <string>
#include <type_traits>
#include <vector>

namespace {
using namespace imp::bench;
namespace fs = std::filesystem;
using Ms = std::chrono::milliseconds;

static_assert(std::is_same_v<decltype(&runBenchmark),
                             RunResult (*)(const BenchConfig&, const Backends&, Now)>);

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
  EXPECT_EQ(result.progress.iterations, 3u);
  EXPECT_EQ(result.progress.tree_size, 4u);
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

TEST_F(BenchRun, MeasuresFinalProgressThenPathOutsidePlanningTime) {
  c.options.planner = PlannerId::ompl_rrtconnect;
  std::vector<std::string> calls;
  scenario<2> = [&](auto& ctx) {
    ctx.checker.isValid(ctx.scene.start);
    time += Ms(35);
    const auto first = ctx.control.elapsedMs();
    time += Ms(7);
    ctx.control.finishMeasured(StopReason::planner_finished, [&] {
      calls.push_back("progress");
      time += Ms(200);
      EXPECT_EQ(ctx.control.elapsedMs(), 42);
      return Progress{std::nullopt, 17};
    }, [&] {
      calls.push_back("path");
      time += Ms(300);
      EXPECT_EQ(ctx.control.elapsedMs(), 42);
      return solved();
    }, first);
    EXPECT_EQ(calls, (std::vector<std::string>{"progress", "path"}));
  };
  const auto result = run();
  EXPECT_EQ(calls.size(), 2u);
  EXPECT_EQ(result.elapsed_ms, 42);
  EXPECT_EQ(result.first_solution_ms, 35);
  EXPECT_FALSE(result.progress.iterations);
  EXPECT_EQ(result.progress.tree_size, 17u);
  EXPECT_EQ(result.collision_checks, 1u);
  const auto rows = records(c.csv_file);
  ASSERT_EQ(rows.size(), 6u);
  EXPECT_EQ(rows[1][6], "40");
  EXPECT_EQ(rows[1][7], "10");
  EXPECT_TRUE(rows[1][11].empty());
  const auto& final = rows[2];
  EXPECT_EQ(final[5], "");
  EXPECT_EQ(final[6], "42");
  EXPECT_EQ(final[7], "10");
  EXPECT_EQ(final[10], "1");
  EXPECT_EQ(final[11], "17");
  EXPECT_FALSE(final[12].empty());
  EXPECT_EQ(readMeta(meta).at("first_solution_ms"), "35");
}

TEST_F(BenchRun, RejectsCounterChangesInEitherFinalMeasurement) {
  for (bool pollute_progress : {true, false}) {
    SCOPED_TRACE(pollute_progress);
    scenario<2> = [&](auto& ctx) {
      ctx.control.finishMeasured(StopReason::planner_finished, [&] {
        if (pollute_progress) ctx.checker.isValid(ctx.scene.start);
        return Progress{0, 1};
      }, [&] {
        if (!pollute_progress) ctx.checker.isMotionValid(ctx.scene.start, ctx.scene.goal);
        return noPath();
      }, {});
    };
    EXPECT_THROW(run(), std::logic_error);
    EXPECT_TRUE(fs::is_empty(c.csv_file.parent_path()));
  }
}

TEST_F(BenchRun, RejectsReentryFromEitherFinalMeasurementEvenIfCaught) {
  const auto progress = [] { return Progress{0, 1}; };
  const std::vector<std::function<void(RunControl&)>> reentries{
      [](RunControl& control) { control.report({0, 1}, noPath); },
      [](RunControl& control) { control.finish(StopReason::planner_finished, {0, 1}, noPath, {}); },
      [&](RunControl& control) { control.finishMeasured(StopReason::planner_finished, progress, noPath, {}); }};
  for (const auto& reenter : reentries) {
    for (bool from_progress : {true, false}) {
      scenario<2> = [&](auto& ctx) {
        ctx.control.finishMeasured(StopReason::planner_finished, [&] {
          if (from_progress) { EXPECT_THROW(reenter(ctx.control), std::logic_error); }
          return progress();
        }, [&] {
          if (!from_progress) { EXPECT_THROW(reenter(ctx.control), std::logic_error); }
          return noPath();
        }, {});
      };
      EXPECT_THROW(run(), std::logic_error);
      EXPECT_TRUE(fs::is_empty(c.csv_file.parent_path()));
    }
  }
}

TEST_F(BenchRun, FailedFinalMeasurementCannotPublishEvenIfBackendCatchesException) {
  for (bool fail_progress : {true, false}) {
    SCOPED_TRACE(fail_progress);
    scenario<2> = [&](auto& ctx) {
      const auto progress = [&] {
        if (fail_progress) throw std::runtime_error("progress failed");
        return Progress{0, 1};
      };
      const auto path = [&]() -> std::optional<PathQuality> {
        EXPECT_FALSE(fail_progress);
        throw std::runtime_error("path failed");
      };
      EXPECT_THROW(ctx.control.finishMeasured(StopReason::planner_finished, progress, path, {}),
                   std::runtime_error);
    };
    EXPECT_THROW(run(), std::logic_error);
    EXPECT_TRUE(fs::is_empty(c.csv_file.parent_path()));
  }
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
  detail::TreeWriter<2> tree(out, clock);
  clock.resume();
  tree.add(0, 0, -1, scene.start);
  tree.rewire(1, 1, 0);
  tree.best(1, 10);
  EXPECT_EQ(control.elapsedMs(), 0);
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

TEST_F(BenchRun, OmplBudgetGridMergesOneMeasuredCompletion) {
  struct Example {
    int completion;
    std::optional<double> first;
    double budget;
    std::vector<int> timestamps;
  };
  const std::vector<Example> cases{
      {12, 12, 100, {12, 20, 40, 60, 80, 100}},
      {37, 37, 100, {20, 37, 40, 60, 80, 100}},
      {45, 37, 100, {20, 40, 45, 60, 80, 100}},
      {40, 40, 100, {20, 40, 60, 80, 100}},
      {40, {}, 95, {20, 40, 60, 80, 95}},
      {100, {}, 100, {20, 40, 60, 80, 100}},
      {125, 115, 100, {20, 40, 60, 80, 100, 125}}};
  c.options.planner = PlannerId::ompl_rrtconnect;
  for (const auto& e : cases) {
    SCOPED_TRACE(e.completion);
    c.options.limits.time_ms = e.budget;
    c.csv_file = dir / (std::to_string(e.completion) + (e.first ? "solved.csv" : "empty.csv"));
    int calls = 0;
    scenario<2> = [&](auto& ctx) {
      ++calls;
      ctx.checker.isValid(ctx.scene.start);
      time += Ms(e.completion);
      ctx.control.finish(StopReason::planner_finished, {3, 9}, e.first ? solved : noPath, e.first);
    };
    EXPECT_EQ(run().elapsed_ms, e.completion);
    EXPECT_EQ(calls, 1);
    auto sidecar = c.csv_file;
    const auto metadata = readMeta(sidecar.replace_extension(".meta"));
    EXPECT_EQ(std::stod(metadata.at("elapsed_ms")), e.completion);
    EXPECT_EQ(metadata.count("gamma_factor"), 0u);
    const auto rows = records(c.csv_file);
    ASSERT_EQ(rows.size(), e.timestamps.size());
    for (std::size_t i = 0; i < rows.size(); ++i) {
      const auto& row = rows[i];
      const auto t = e.timestamps[i];
      const bool observed = t == e.completion;
      const bool reached = e.first && t >= *e.first;
      EXPECT_EQ(row[6], std::to_string(t));
      EXPECT_EQ(row[7], reached ? "10" : "inf");
      EXPECT_EQ(row[8], reached ? "1" : "");
      EXPECT_EQ(row[9], reached ? "0" : "");
      EXPECT_EQ(row[5], observed ? "3" : "");
      EXPECT_EQ(row[10], observed ? "1" : "");
      EXPECT_EQ(row[11], observed ? "9" : "");
      EXPECT_EQ(!row[12].empty(), observed);
    }
  }
}

TEST_F(BenchRun, InvalidDumpFilenameRejectedBeforeOutputSetup) {
  scenario<2> = [](auto&) { ADD_FAILURE() << "backend called"; };
  for (const char* leaf : {"new/", "new/.", "new/.."}) {
    c.dump_file = dir / leaf;
    EXPECT_THROW(run(), InvalidBenchmarkInput);
    EXPECT_TRUE(fs::is_empty(dir));
  }
}

TEST_F(BenchRun, OverflowingGridRatioStillLogsNextCheckpoint) {
  c.options.log_interval_ms = std::numeric_limits<double>::denorm_min();
  scenario<2> = [&](auto& ctx) {
    time += Ms(1);
    ctx.control.report({1, 2}, noPath);
    EXPECT_FALSE(ctx.control.logDue());
    time += Ms(1);
    EXPECT_TRUE(ctx.control.logDue());
    ctx.control.report({2, 3}, noPath);
    time += Ms(1);
    finishEmpty(ctx);
  };
  run();
  EXPECT_EQ(records(c.csv_file).size(), 3u);
}

TEST_F(BenchRun, OmplRejectsOversizedGridBeforeExecution) {
  c.options.planner = PlannerId::ompl_rrtconnect;
  c.options.log_interval_ms = 0.000001;
  scenario<2> = [](auto&) { ADD_FAILURE() << "backend called"; };
  EXPECT_THROW(run(), InvalidBenchmarkInput);
  EXPECT_TRUE(fs::is_empty(dir));
}

TEST_F(BenchRun, InvalidMetricsFailInsideReportAndFinish) {
  for (double value : {-1.0, std::numeric_limits<double>::infinity(),
                       std::numeric_limits<double>::quiet_NaN()}) {
    for (bool final : {false, true}) {
      c.csv_file = dir / (std::to_string(value) + (final ? "-final.csv" : "-report.csv"));
      scenario<2> = [&](auto& ctx) {
        time += Ms(20);
        auto invalid = [&] { return PathQuality{1, value, 0}; };
        if (final) {
          EXPECT_THROW(ctx.control.finish(StopReason::planner_finished, {1, 1}, invalid, 0), std::invalid_argument);
        } else {
          EXPECT_THROW(ctx.control.report({1, 1}, invalid), std::invalid_argument);
        }
      };
      EXPECT_THROW(run(), std::logic_error);
      EXPECT_FALSE(fs::exists(c.csv_file));
    }
  }
}

TEST_F(BenchRun, AllSolvedPlannersRequireFirstSolutionTime) {
  for (auto id : {PlannerId::rrt_star, PlannerId::informed_rrt_star, PlannerId::ompl_rrtconnect}) {
    c.options.planner = id;
    c.csv_file = dir / (std::to_string(static_cast<int>(id)) + ".csv");
    scenario<2> = [](auto& ctx) {
      ctx.control.finish(StopReason::planner_finished, {1, 2}, solved, {});
    };
    EXPECT_THROW(run(), std::logic_error);
    EXPECT_FALSE(fs::exists(c.csv_file));
  }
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

TEST_F(BenchRun, InvalidPlannerIsRejectedBeforeBackendSelectionOrOutput) {
  c.options.planner = static_cast<PlannerId>(-1);
  backends.select2 = [](PlannerId) -> ExecutePlanner<2> {
    ADD_FAILURE() << "Backend selector called for invalid planner ID";
    return nullptr;
  };
  EXPECT_THROW(runBenchmark(c, backends), InvalidBenchmarkInput);
  EXPECT_TRUE(fs::is_empty(dir));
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
