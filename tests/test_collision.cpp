#include "imp/collision_checker.hpp"

#include <algorithm>
#include <cmath>
#include <limits>
#include <type_traits>

#include <gtest/gtest.h>

namespace {

static_assert(std::is_constructible_v<imp::CollisionChecker<2>, const imp::Scene<2>&>);
static_assert(!std::is_constructible_v<imp::CollisionChecker<2>, imp::Scene<2>&&>);
static_assert(!std::is_constructible_v<imp::CollisionChecker<2>, const imp::Scene<2>&&>);

// Default rest = 5 puts extra axes inside the [4, 6] obstacle so 2D cases also hit in 3D/4D
template <int D>
imp::State<D> point(double x, double y, double rest = 5) {
  imp::State<D> p = imp::State<D>::Constant(rest);
  p[0] = x;
  p[1] = y;
  return p;
}

template <typename Dim>
class Collision : public ::testing::Test {
 protected:
  static constexpr int D = Dim::value;
  imp::Scene<D> scene;

  void SetUp() override {
    scene.bounds = {imp::State<D>::Zero(), imp::State<D>::Constant(10)};
    scene.start = point<D>(1, 1);
    scene.goal = point<D>(9, 9);
    scene.boxes = {{imp::State<D>::Constant(4), imp::State<D>::Constant(6)}};
  }
};

using Dims = ::testing::Types<std::integral_constant<int, 2>,
                              std::integral_constant<int, 3>,
                              std::integral_constant<int, 4>>;
TYPED_TEST_SUITE(Collision, Dims);

TYPED_TEST(Collision, ClosedWorkspaceAndObstacles) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  EXPECT_TRUE(checker.isValid(point<D>(2, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(-1, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(11, 5)));
  EXPECT_TRUE(checker.isValid(point<D>(0, 5)));
  EXPECT_TRUE(checker.isValid(point<D>(10, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(5, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(6, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(4, 4)));
  EXPECT_FALSE(checker.isValid(point<D>(4, 4, 4)));
}

TYPED_TEST(Collision, CrossingContainedFreeAndTangentSegments) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  EXPECT_TRUE(checker.isMotionValid(point<D>(1, 5), point<D>(3, 5)));
  EXPECT_TRUE(checker.isMotionValid(point<D>(2, 3), point<D>(8, 3)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 5), point<D>(8, 5)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(8, 5), point<D>(2, 5)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(4.5, 5), point<D>(5.5, 5)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 5), point<D>(4, 5)));
  // x + y = 8 touches the box only at x = y = 4
  EXPECT_FALSE(checker.isMotionValid(point<D>(3, 5), point<D>(5, 3)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(3, 5, 4), point<D>(5, 3, 4)));
}

TYPED_TEST(Collision, ParallelAndNearParallelAtFace) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  const double below = std::nextafter(4.0, 0.0);
  const double above = std::nextafter(4.0, 5.0);
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 4), point<D>(8, 4)));
  EXPECT_TRUE(checker.isMotionValid(point<D>(2, below), point<D>(8, below)));
  // x reaches 4 at t = 1/3, while y is already inside [4, 6]
  EXPECT_FALSE(checker.isMotionValid(point<D>(below, 3), point<D>(above, 7)));
}

TYPED_TEST(Collision, DegenerateSegmentsAndWorkspaceEndpoints) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  for (const double x : {2., 4., 5.}) {
    const auto p = point<D>(x, 5);
    EXPECT_EQ(checker.isMotionValid(p, p), x == 2);
  }
  EXPECT_TRUE(checker.isMotionValid(point<D>(0, 2), point<D>(10, 2)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(-1, 2), point<D>(2, 2)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 2), point<D>(11, 2)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(-1, 2), point<D>(11, 2)));
}

TYPED_TEST(Collision, ClipsLastAxis) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  auto a = point<D>(5, 5);
  auto b = a;
  a[D - 1] = 3;
  b[D - 1] = 7;
  EXPECT_TRUE(checker.isValid(a));
  EXPECT_TRUE(checker.isMotionValid(a, a));
  EXPECT_FALSE(checker.isMotionValid(a, b));
}

TYPED_TEST(Collision, NarrowPassage) {
  constexpr int D = TypeParam::value;
  this->scene.boxes = {{point<D>(4, 0, 0), point<D>(6, 4.75, 10)},
                       {point<D>(4, 5.25, 0), point<D>(6, 10, 10)}};
  const imp::CollisionChecker<D> checker(this->scene);
  EXPECT_TRUE(checker.isMotionValid(point<D>(2, 5), point<D>(8, 5)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 4.75), point<D>(8, 4.75)));
}

TYPED_TEST(Collision, ObstacleOrder) {
  constexpr int D = TypeParam::value;
  this->scene.boxes.push_back({point<D>(1, 1, 1), point<D>(2, 2, 2)});
  for (int order = 0; order < 2; ++order) {
    std::reverse(this->scene.boxes.begin(), this->scene.boxes.end());
    const imp::CollisionChecker<D> checker(this->scene);
    EXPECT_FALSE(checker.isValid(point<D>(5, 5)));
    EXPECT_FALSE(checker.isMotionValid(point<D>(2, 5), point<D>(8, 5)));
    // The small box is 0.5 away and the original box is farther than that
    EXPECT_EQ(checker.clearance(point<D>(2.5, 1.5, 1.5)), 0.5);
    EXPECT_EQ(checker.motionChecks(), 1u);
    EXPECT_EQ(checker.stateChecks(), 1u);
  }
}

TYPED_TEST(Collision, ClearanceToObstacleAndWorkspace) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  EXPECT_EQ(checker.clearance(point<D>(3, 5)), 1);
  EXPECT_DOUBLE_EQ(checker.clearance(point<D>(3, 3)), std::sqrt(2.0));
  EXPECT_DOUBLE_EQ(checker.clearance(point<D>(3, 3, 3)), std::sqrt(double(D)));
  EXPECT_EQ(checker.clearance(point<D>(0.5, 5)), 0.5);
  EXPECT_EQ(checker.clearance(point<D>(0, 5)), 0);
  EXPECT_EQ(checker.clearance(point<D>(-1, 5)), 0);
  EXPECT_EQ(checker.clearance(point<D>(4, 5)), 0);
  EXPECT_EQ(checker.clearance(point<D>(5, 5)), 0);
}

TYPED_TEST(Collision, EmptySceneUsesWorkspace) {
  constexpr int D = TypeParam::value;
  this->scene.boxes.clear();
  const imp::CollisionChecker<D> checker(this->scene);
  EXPECT_TRUE(checker.isValid(point<D>(5, 5)));
  EXPECT_TRUE(checker.isMotionValid(point<D>(0, 5), point<D>(10, 5)));
  EXPECT_EQ(checker.clearance(point<D>(2, 5)), 2);
}

TYPED_TEST(Collision, NonFiniteQueries) {
  constexpr int D = TypeParam::value;
  const imp::CollisionChecker<D> checker(this->scene);
  const auto free = point<D>(2, 5);
  for (const double invalid : {imp::kInf, -imp::kInf, std::numeric_limits<double>::quiet_NaN()}) {
    auto q = free;
    q[D - 1] = invalid;
    EXPECT_FALSE(checker.isValid(q));
    EXPECT_FALSE(checker.isMotionValid(q, free));
    EXPECT_FALSE(checker.isMotionValid(free, q));
    EXPECT_EQ(checker.clearance(q), 0);
  }
}

TYPED_TEST(Collision, CountsPublicCallsAndResets) {
  constexpr int D = TypeParam::value;
  imp::CollisionChecker<D> checker(this->scene);
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(checker.motionChecks(), 0u);
  EXPECT_TRUE(checker.isValid(point<D>(2, 5)));
  EXPECT_FALSE(checker.isValid(point<D>(-1, 5)));
  EXPECT_TRUE(checker.isMotionValid(point<D>(2, 3), point<D>(8, 3)));
  EXPECT_FALSE(checker.isMotionValid(point<D>(2, 5), point<D>(8, 5)));
  EXPECT_EQ(checker.clearance(point<D>(3, 5)), 1);
  EXPECT_EQ(checker.clearance(point<D>(5, 5)), 0);
  for (int read = 0; read < 2; ++read) {
    EXPECT_EQ(checker.stateChecks(), 2u);
    EXPECT_EQ(checker.motionChecks(), 2u);
  }
  checker.resetCounters();
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(checker.motionChecks(), 0u);
  // Motion check should not touch stateChecks()
  EXPECT_FALSE(checker.isMotionValid(point<D>(-1, 2), point<D>(2, 2)));
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(checker.motionChecks(), 1u);
}

TEST(CollisionNumeric, LargeDiagonalMissesOppositeQuadrant) {
  constexpr double m = 1e308;
  imp::Scene<2> scene;
  scene.bounds = {point<2>(-m, -m), point<2>(m, m)};
  scene.boxes = {{point<2>(-m/2, m/4), point<2>(-m/4, m/2)}};
  const imp::CollisionChecker<2> checker(scene);
  // First segment has x = y while the box has x < 0 < y, other diagonal crosses it
  EXPECT_TRUE(checker.isMotionValid(scene.bounds.lo, scene.bounds.hi));
  EXPECT_FALSE(checker.isMotionValid(point<2>(-m, m), point<2>(m, -m)));
}

TEST(CollisionNumeric, NearEndpointMissIsIndependentOfDirection) {
  imp::Scene<2> scene;
  scene.bounds = {point<2>(0, 0), point<2>(1, 1)};
  const auto origin = point<2>(0, 0);
  const auto end = point<2>(1, 1);
  for (const double tiny : {0x1p-120, std::numeric_limits<double>::denorm_min()}) {
    scene.boxes = {{point<2>(2 * tiny, 0), point<2>(0.5, tiny)}};
    const imp::CollisionChecker<2> checker(scene);
    // Segment has x = y at every point, while the box requires x > y
    EXPECT_TRUE(checker.isMotionValid(origin, end)) << tiny;
    EXPECT_TRUE(checker.isMotionValid(end, origin)) << tiny;
  }
}

TEST(CollisionNumeric, NearEndpointCornerContactIsIndependentOfDirection) {
  imp::Scene<2> scene;
  scene.bounds = {point<2>(0, -1), point<2>(1, 1)};
  const auto a = point<2>(1, 1);
  for (const double tiny : {0x1p-53, 0x1p-64, 0x1p-113}) {
    const auto b = point<2>(0, -tiny);
    scene.boxes = {{point<2>(tiny, -tiny), point<2>(1, tiny * tiny)}};
    const imp::CollisionChecker<2> checker(scene);
    // y = (1 + tiny) * x - tiny, in the box x >= tiny and y <= tiny^2
    // Both inequalities hold only at the corner (tiny, tiny^2)
    EXPECT_FALSE(checker.isMotionValid(a, b)) << tiny;
    EXPECT_FALSE(checker.isMotionValid(b, a)) << tiny;
  }
}

TEST(CollisionIntegration, LoadsAS01Example) {
  const auto scene = imp::Scene<2>::load(IMP_TEST_DATA_DIR "/example_2d.scene");
  const imp::CollisionChecker<2> checker(scene);
  EXPECT_TRUE(checker.isValid(scene.start));
  EXPECT_TRUE(checker.isValid(scene.goal));
  EXPECT_FALSE(checker.isMotionValid(scene.start, scene.goal));
  EXPECT_FALSE(checker.isValid(point<2>(35, 60)));
  EXPECT_EQ(checker.clearance(scene.start), 5);
}

}  // namespace
