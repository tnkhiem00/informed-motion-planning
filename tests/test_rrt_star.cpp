#include "imp/collision_checker.hpp"
#include "imp/rrt_star.hpp"
#include "imp/sampler.hpp"
#include "imp/scene.hpp"
#include <gtest/gtest.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <limits>
#include <sstream>
#include <thread>
#include <type_traits>

namespace {
template <int D>
imp::Scene<D> openScene() {
  imp::Scene<D> scene;
  scene.bounds = {imp::State<D>::Zero(), imp::State<D>::Constant(10.0)};
  scene.start = imp::State<D>::Zero();
  scene.goal = imp::State<D>::Zero();
  scene.goal[0] = 10.0;
  return scene;
}

template <int D>
imp::RRTStar<D> plannerFor(const imp::Scene<D>& scene,
    const imp::CollisionChecker<D>& checker,
    typename imp::RRTStar<D>::Options options,
    imp::HyperellipsoidSampler<D>& sampler) {
  return {scene.bounds, scene.start, scene.goal,
      [&sampler](double, std::mt19937_64& rng) { return sampler.sample(rng); },
      [&checker](const auto& q) { return checker.isValid(q); },
      [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); },
      options, [&sampler](double cost) { sampler.setCost(cost); },
      [&checker](const auto& q) { return checker.clearance(q); }};
}
}

TEST(RRTStar, StraightPathInTwoThreeFourDimensions) {
  auto run = [](auto dim) {
    constexpr int D = decltype(dim)::value;
    auto scene = openScene<D>();
    imp::CollisionChecker<D> checker(scene);
    imp::HyperellipsoidSampler<D> sampler(scene.bounds, scene.start, scene.goal, 0.0);
    typename imp::RRTStar<D>::Options options;
    options.eta = 2.0;
    options.goal_bias = 1.0;
    options.max_time_ms = 0.0;
    options.max_iterations = 20;
    const auto result = plannerFor(scene, checker, options, sampler).solve(42);
    ASSERT_TRUE(result.solved);
    EXPECT_NEAR(result.best_cost, 10.0, 1e-12);
    EXPECT_NEAR(result.clearance, 0.0, 1e-12);
    EXPECT_NEAR(result.smoothness, 0.0, 1e-12);
    EXPECT_EQ(checker.motionChecks(), result.collision_checks);
  };
  run(std::integral_constant<int, 2>{});
  run(std::integral_constant<int, 3>{});
  run(std::integral_constant<int, 4>{});
}

TEST(RRTStar, RandomSamplingConvergesWithinFivePercentForBothModes) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  for (bool informed : {false, true}) {
    imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
    imp::RRTStar<2>::Options options;
    options.informed = informed;
    options.eta = 1.5;
    options.goal_bias = 0.05;
    options.max_time_ms = 0.0;
    options.max_iterations = 5000;
    const auto result = plannerFor(scene, checker, options, sampler).solve(20261130);
    ASSERT_TRUE(result.solved) << "informed=" << informed;
    EXPECT_LE(result.best_cost, 1.05 * (scene.goal - scene.start).norm())
        << "informed=" << informed;
  }
}

TEST(RRTStar, CollisionBudgetMatchesChecker) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.max_time_ms = 0.0;
  options.max_collision_checks = 1;
  options.goal_bias = 1.0;
  const auto result = plannerFor(scene, checker, options, sampler).solve(1);
  EXPECT_EQ(result.collision_checks, 1u);
  EXPECT_EQ(checker.motionChecks(), 1u);
  EXPECT_EQ(result.nodes_expanded, 2);
}

TEST(RRTStar, SameSeedReproducesPath) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  imp::RRTStar<2>::Options options;
  options.eta = 2.0;
  options.goal_bias = 0.05;
  options.max_time_ms = 0.0;
  options.max_iterations = 80;
  auto run = [&] {
    imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
    return plannerFor(scene, checker, options, sampler).solve(2670322);
  };
  const auto first = run(), second = run();
  EXPECT_EQ(first.iterations, second.iterations);
  EXPECT_DOUBLE_EQ(first.best_cost, second.best_cost);
  ASSERT_EQ(first.path.size(), second.path.size());
  for (std::size_t i = 0; i < first.path.size(); ++i)
    EXPECT_NEAR((first.path[i] - second.path[i]).norm(), 0.0, 1e-12);
}

TEST(RRTStar, FindsValidPathThroughNarrowCorridor) {
  std::istringstream input("dim 2\nbounds 0 0 10 10\nstart 1 2\ngoal 9 2\n"
                           "box 4 0 6 7\n");
  auto scene = imp::Scene<2>::parse(input);
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.eta = 1.0;
  options.goal_bias = 0.05;
  options.max_time_ms = 0.0;
  options.max_iterations = 50000;
  const auto result = plannerFor(scene, checker, options, sampler).solve(7);
  ASSERT_TRUE(result.solved);
  EXPECT_GT(result.best_cost, 8.0);
  for (std::size_t i = 1; i < result.path.size(); ++i)
    EXPECT_TRUE(checker.isMotionValid(result.path[i - 1], result.path[i]));
}

TEST(RRTStar, InformedSamplerReceivesImprovedCost) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.eta = 2.0;
  options.goal_bias = 0.0;
  options.max_time_ms = 0.0;
  options.max_iterations = 12;
  for (bool informed : {false, true}) {
    for (bool rewire : {false, true}) {
      options.informed = informed;
      options.rewire = rewire;
      sampler.setCost(imp::kInf);
      std::vector<double> sampled_costs;
      imp::RRTStar<2> planner(scene.bounds, scene.start, scene.goal,
          [&sampler, &sampled_costs, &scene](double cost, std::mt19937_64&) {
            sampled_costs.push_back(cost);
            sampler.setCost(cost);
            return scene.goal;
          },
          [&checker](const auto& q) { return checker.isValid(q); },
          [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); },
          options, [&sampler](double cost) { sampler.setCost(cost); },
          [&checker](const auto& q) { return checker.clearance(q); });
      const auto result = planner.solve(2);
      ASSERT_TRUE(result.solved);
      ASSERT_GT(sampled_costs.size(), 1u);
      if (informed) {
        EXPECT_TRUE(sampler.hasSolution());
        EXPECT_DOUBLE_EQ(sampler.cost(), result.best_cost);
        EXPECT_TRUE(std::any_of(sampled_costs.begin(), sampled_costs.end(),
                                [](double cost) { return std::isfinite(cost); }));
      } else {
        EXPECT_FALSE(sampler.hasSolution());
        EXPECT_TRUE(std::all_of(sampled_costs.begin(), sampled_costs.end(),
                                [](double cost) { return std::isinf(cost); }));
      }
    }
  }
}

TEST(RRTStar, StartEqualsGoalIsAnInitialZeroCostSolution) {
  auto scene = openScene<2>();
  scene.goal = scene.start;
  imp::CollisionChecker<2> checker(scene);
  for (bool informed : {false, true}) {
    imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
    imp::RRTStar<2>::Options options;
    options.informed = informed;
    options.max_time_ms = 0.0;
    options.max_iterations = 5;
    const auto result = plannerFor(scene, checker, options, sampler).solve(7);
    EXPECT_TRUE(result.solved);
    EXPECT_DOUBLE_EQ(result.best_cost, 0.0);
    ASSERT_EQ(result.path.size(), 1u);
    if (informed) {
      EXPECT_TRUE(sampler.hasSolution());
      EXPECT_DOUBLE_EQ(sampler.cost(), 0.0);
    }
  }
}

TEST(RRTStar, DistinctNearbyGoalIsNotCollapsedIntoStart) {
  auto scene = openScene<2>();
  scene.goal[0] = 1e-13;
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.eta = 1.0;
  options.goal_bias = 1.0;
  options.max_time_ms = 0.0;
  options.max_iterations = 1;
  const auto result = plannerFor(scene, checker, options, sampler).solve(7);
  ASSERT_TRUE(result.solved);
  EXPECT_GT(result.best_cost, 0.0);
  ASSERT_EQ(result.path.size(), 2u);
  EXPECT_NEAR((result.path.front() - scene.start).norm(), 0.0, 0.0);
  EXPECT_NEAR((result.path.back() - scene.goal).norm(), 0.0, 0.0);
  EXPECT_EQ(result.collision_checks, 1u);
  EXPECT_EQ(result.collision_checks, checker.motionChecks());
}

TEST(RRTStar, DoesNotCountIterationInterruptedDuringParentSearch) {
  auto scene = openScene<2>();
  scene.goal = imp::State<2>(10.0, 0.0);
  imp::CollisionChecker<2> checker(scene);
  imp::RRTStar<2>::Options options;
  options.eta = 3.0;
  options.goal_bias = 0.0;
  options.max_time_ms = 0.0;
  options.max_iterations = 10;
  options.max_collision_checks = 2;
  const std::vector<imp::State<2>> samples{{2.0, 0.0}, {2.5, 1.0}};
  std::size_t sample_index = 0;
  imp::RRTStar<2> planner(scene.bounds, scene.start, scene.goal,
      [&](double, std::mt19937_64&) { return samples.at(sample_index++); },
      [&checker](const auto& q) { return checker.isValid(q); },
      [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); },
      options);
  const auto result = planner.solve(7);
  EXPECT_EQ(result.collision_checks, 2u);
  EXPECT_EQ(result.iterations, 1);
  EXPECT_EQ(result.nodes_expanded, 2);
}

TEST(RRTStar, RejectsInvalidBounds) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.max_time_ms = 0.0;
  options.max_iterations = 1;
  auto invalid_bounds = scene.bounds;
  invalid_bounds.hi[0] = invalid_bounds.lo[0];
  EXPECT_THROW((imp::RRTStar<2>(invalid_bounds, scene.start, scene.goal,
      [&sampler](double, std::mt19937_64& rng) { return sampler.sample(rng); },
      [&checker](const auto& q) { return checker.isValid(q); },
      [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); }, options)),
      std::invalid_argument);
  invalid_bounds = scene.bounds;
  invalid_bounds.hi[0] = std::numeric_limits<double>::infinity();
  EXPECT_THROW((imp::RRTStar<2>(invalid_bounds, scene.start, scene.goal,
      [&sampler](double, std::mt19937_64& rng) { return sampler.sample(rng); },
      [&checker](const auto& q) { return checker.isValid(q); },
      [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); }, options)),
      std::invalid_argument);
}

TEST(RRTStar, ExcludesInitialPathMetricTimeFromElapsed) {
  auto scene = openScene<2>();
  scene.goal = scene.start;
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.max_time_ms = 0.0;
  options.max_iterations = 1;
  imp::RRTStar<2> planner(scene.bounds, scene.start, scene.goal,
      [&sampler](double, std::mt19937_64& rng) { return sampler.sample(rng); },
      [&checker](const auto& q) { return checker.isValid(q); },
      [&checker](const auto& a, const auto& b) { return checker.isMotionValid(a, b); },
      options, {}, [](const auto&) {
        std::this_thread::sleep_for(std::chrono::milliseconds(40));
        return 0.0;
      });
  const auto result = planner.solve(7);
  EXPECT_LT(result.elapsed_ms, 20.0);
}

TEST(RRTStar, ExcludesProgressCallbackTimeFromElapsed) {
  auto scene = openScene<2>();
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.max_time_ms = 0.0;
  options.max_iterations = 5;
  options.log_interval_ms = 0.000001;
  options.goal_bias = 1.0;
  auto planner = plannerFor(scene, checker, options, sampler);
  int callbacks = 0;
  const auto start = std::chrono::steady_clock::now();
  const auto result = planner.solve(7, [&](const auto&) {
    ++callbacks;
    std::this_thread::sleep_for(std::chrono::milliseconds(20));
  });
  const double wall_ms = std::chrono::duration<double, std::milli>(
      std::chrono::steady_clock::now() - start).count();
  ASSERT_GT(callbacks, 0);
  EXPECT_EQ(result.iterations, 5);
  EXPECT_GT(wall_ms - result.elapsed_ms, callbacks * 15.0);
}

TEST(RRTStar, ReportsProgressWhenEveryMotionIsBlocked) {
  std::istringstream input("dim 2\nbounds 0 0 10 10\nstart 1 5\ngoal 9 5\n"
                           "box 4 0 6 10\n");
  auto scene = imp::Scene<2>::parse(input);
  imp::CollisionChecker<2> checker(scene);
  imp::HyperellipsoidSampler<2> sampler(scene.bounds, scene.start, scene.goal, 0.0);
  imp::RRTStar<2>::Options options;
  options.eta = 10.0;
  options.goal_bias = 1.0;
  options.max_time_ms = 0.0;
  options.max_iterations = 100;
  options.log_interval_ms = 0.000001;
  auto planner = plannerFor(scene, checker, options, sampler);
  int reports = 0;
  const auto result = planner.solve(7, [&](const auto& snapshot) {
    ++reports;
    EXPECT_FALSE(snapshot.solved);
  });
  EXPECT_FALSE(result.solved);
  EXPECT_EQ(result.iterations, 100);
  EXPECT_GT(reports, 0);
}

TEST(RRTStar, RewiringUpdatesCostOfGoalConnectedDescendant) {
  auto scene = openScene<2>();
  scene.goal = imp::State<2>(4.0, 5.0);
  imp::CollisionChecker<2> checker(scene);
  const std::vector<imp::State<2>> samples{
      {4.0, 0.0}, {4.0, 4.0}, {2.0, 0.0}};
  const auto run = [&](bool rewire) {
    imp::RRTStar<2>::Options options;
    options.eta = 5.0;
    options.goal_bias = 0.0;
    options.max_time_ms = 0.0;
    options.max_iterations = 3;
    options.rewire = rewire;
    int sample_index = 0;
    imp::RRTStar<2> planner(scene.bounds, scene.start, scene.goal,
        [&](double, std::mt19937_64&) { return samples.at(sample_index++); },
        [&](const auto& q) { return checker.isValid(q); },
        [&](const auto& a, const auto& b) {
          const bool root_to_second = (a - imp::State<2>(0.0, 0.0)).norm() < 1e-12 &&
                                      (b - imp::State<2>(4.0, 4.0)).norm() < 1e-12;
          return (a - b).norm() < 1e-12 ? checker.isMotionValid(a, b)
                                       : !root_to_second && checker.isMotionValid(a, b);
        }, options);
    return planner.solve(7);
  };
  const auto result = run(true);
  const auto without_rewire = run(false);
  ASSERT_TRUE(result.solved);
  ASSERT_TRUE(without_rewire.solved);
  EXPECT_NEAR(result.best_cost, 2.0 + std::sqrt(20.0) + 1.0, 1e-12);
  EXPECT_LT(result.best_cost, without_rewire.best_cost);
  ASSERT_EQ(result.path.size(), 4u);
  EXPECT_NEAR((result.path[1] - imp::State<2>(2.0, 0.0)).norm(), 0.0, 1e-12);
  EXPECT_NEAR((result.path[2] - imp::State<2>(4.0, 4.0)).norm(), 0.0, 1e-12);
}
