#include "imp/optimal.hpp"

#include <cmath>
#include <sstream>
#include <string>

#include <gtest/gtest.h>

namespace {

imp::Scene<2> scene(const std::string& boxes = "") {
  std::istringstream input("dim 2\nbounds 0 0 10 10\nstart 1 5\ngoal 9 5\n" + boxes);
  return imp::Scene<2>::parse(input);
}

TEST(Optimal, EmptySceneHasEuclideanCost) {
  auto s = scene();
  s.start = {1, 1};
  s.goal = {4, 5};
  EXPECT_DOUBLE_EQ(imp::optimalCost2D(s), 5);
}

TEST(Optimal, ValidCoincidentEndpointsHaveZeroCost) {
  auto s = scene();
  s.goal = s.start;
  EXPECT_DOUBLE_EQ(imp::optimalCost2D(s), 0);
}

TEST(Optimal, SingleBoxMatchesHandCalculatedDetour) {
  const auto s = scene("box 4 4 6 6\n");
  const double cost = imp::optimalCost2D(s);
  // Hai đoạn chéo dài sqrt(10), nối với cạnh hộp dài 2.
  const double exactLimit = 2 * std::sqrt(10.0) + 2;
  EXPECT_GT(cost, exactLimit);
  EXPECT_NEAR(cost, exactLimit, 1e-4);
}

TEST(Optimal, MultipleBoxesRequireSeveralTurns) {
  const auto s = scene("box 3 0 4 7\nbox 6 3 7 10\n");
  // Đi qua (3,7), (4,7), (6,3), (7,3) trong giới hạn ε → 0.
  const double exactLimit = 4 * std::sqrt(2.0) + 2 + std::sqrt(20.0);
  EXPECT_NEAR(imp::optimalCost2D(s), exactLimit, 2e-4);
}

TEST(Optimal, WallAcrossWorkspaceIsUnreachable) {
  EXPECT_EQ(imp::optimalCost2D(scene("box 4 0 6 10\n")), imp::kInf);
}

TEST(Optimal, TouchingBoxesLeaveNoGap) {
  EXPECT_EQ(imp::optimalCost2D(scene("box 4 0 6 5\nbox 4 5 6 10\n")), imp::kInf);
}

TEST(Optimal, InvalidEndpointsHaveInfiniteCost) {
  auto s = scene("box 0 4 2 6\n");
  EXPECT_EQ(imp::optimalCost2D(s), imp::kInf);
  s = scene("box 8 4 10 6\n");
  EXPECT_EQ(imp::optimalCost2D(s), imp::kInf);
  s = scene();
  s.goal = {11, 5};
  EXPECT_EQ(imp::optimalCost2D(s), imp::kInf);
}

TEST(Optimal, EndpointOnObstacleBoundaryIsInvalid) {
  auto s = scene("box 1 4 2 6\n");
  EXPECT_EQ(imp::optimalCost2D(s), imp::kInf);
  s.goal = s.start;
  EXPECT_EQ(imp::optimalCost2D(s), imp::kInf);
}

TEST(Optimal, OverlappingAndDuplicateBoxesDoNotCreateShortcuts) {
  const auto s = scene("box 4 4 5.5 6\nbox 4.5 4 6 6\nbox 4 4 5.5 6\n");
  EXPECT_NEAR(imp::optimalCost2D(s), 2 * std::sqrt(10.0) + 2, 1e-4);
}

TEST(Optimal, NarrowPassageRemainsTraversable) {
  auto s = scene("box 4 0 6 4.999\nbox 4 5.001 6 10\n");
  s.start = {1, 4};
  s.goal = {9, 4};
  const double exactLimit = 2 * std::hypot(3.0, 0.999) + 2;
  EXPECT_NEAR(imp::optimalCost2D(s), exactLimit, 1e-4);
}

TEST(Optimal, GapBelowDefaultEpsilonUsesShorterDetour) {
  // Ca review: khe sát trần chỉ rộng 5e-6, nhỏ hơn ε mặc định (1e-5).
  auto s = scene("box 4 1 6 9.999995\n");
  s.start = {1, 9};
  s.goal = {9, 9};
  const imp::State<2> left{3.999, 9.999997};
  const imp::State<2> right{6.001, 9.999997};
  const imp::CollisionChecker<2> checker(s);
  ASSERT_TRUE(checker.isMotionValid(s.start, left));
  ASSERT_TRUE(checker.isMotionValid(left, right));
  ASSERT_TRUE(checker.isMotionValid(right, s.goal));
  const double witness = imp::distance(s.start, left) + imp::distance(left, right) +
                         imp::distance(right, s.goal);
  const double cost = imp::optimalCost2D(s);
  EXPECT_LE(cost, witness);
  EXPECT_NEAR(cost, 2 * std::hypot(3.0, 0.999995) + 2, 1e-5);
}

TEST(Optimal, SubEpsilonGapBetweenBoxesRemainsTraversable) {
  auto s = scene("box 4 0 6 4.999999\nbox 4 5.000001 6 10\n");
  s.start = {1, 4};
  s.goal = {9, 4};
  EXPECT_NEAR(imp::optimalCost2D(s), 2 * std::hypot(3.0, 0.999999) + 2, 1e-5);
}

TEST(Optimal, RoundedCornerOffsetStillStaysOutsideObstacle) {
  auto s = scene("box 4 4 6 6\n");
  s.start = {std::nextafter(4.0, 0.0), 5};
  // Start sát mặt trái khiến ε thích nghi nhỏ hơn một ulp tại góc hộp.
  EXPECT_NEAR(imp::optimalCost2D(s), 3 + std::sqrt(10.0), 1e-12);
}

TEST(Optimal, StraightPathAlongWorkspaceBoundaryIsAllowed) {
  auto s = scene("box 4 4 6 6\n");
  s.start = {0, 0};
  s.goal = {10, 0};
  EXPECT_DOUBLE_EQ(imp::optimalCost2D(s), 10);
}

TEST(Optimal, ScalingWorkspaceScalesReferenceCost) {
  auto s = scene("box 4 4 6 6\n");
  const double cost = imp::optimalCost2D(s);
  s.bounds.lo *= 100;
  s.bounds.hi *= 100;
  s.start *= 100;
  s.goal *= 100;
  for (auto& box : s.boxes) {
    box.lo *= 100;
    box.hi *= 100;
  }
  EXPECT_NEAR(imp::optimalCost2D(s), 100 * cost, 1e-10);
}

}  // namespace
