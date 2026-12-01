#include "ompl_adapters.hpp"

#include <gtest/gtest.h>

#include <cmath>
#include <limits>
#include <type_traits>

namespace {
namespace ob = ompl::base;
using imp::ompl_adapters::fromOmpl;
using imp::ompl_adapters::makeSpaceInformation;
using imp::ompl_adapters::toOmpl;

template <class Dimension>
class OmplAdapterSpace : public ::testing::Test {};

using Dimensions = ::testing::Types<std::integral_constant<int, 2>, std::integral_constant<int, 3>,
                                   std::integral_constant<int, 4>>;
TYPED_TEST_SUITE(OmplAdapterSpace, Dimensions);

TYPED_TEST(OmplAdapterSpace, CopiesCoordinatesAndBoundsInAxisOrder) {
  constexpr int D = TypeParam::value;
  imp::Scene<D> scene;
  imp::State<D> q;
  for (int axis = 0; axis < D; ++axis) {
    scene.bounds.lo[axis] = -5.0 - axis;
    scene.bounds.hi[axis] = 2.0 + 3 * axis;
    q[axis] = std::nextafter(-1.0 - axis, 0.0);
  }
  imp::CollisionChecker<D> checker(scene);
  auto si = makeSpaceInformation(scene, checker);
  const auto* space = dynamic_cast<const ob::RealVectorStateSpace*>(si->getStateSpace().get());
  ASSERT_NE(space, nullptr);
  ASSERT_EQ(space->getDimension(), D);
  ob::ScopedState<ob::RealVectorStateSpace> state(si);
  toOmpl(q, state.get());
  for (int axis = 0; axis < D; ++axis) {
    EXPECT_EQ(space->getBounds().low[axis], scene.bounds.lo[axis]);
    EXPECT_EQ(space->getBounds().high[axis], scene.bounds.hi[axis]);
    EXPECT_EQ(state[axis], q[axis]);
  }
  const auto copy = fromOmpl<D>(state.get());
  state[D - 1] = scene.bounds.hi[D - 1] + 1;
  EXPECT_EQ(copy, q);
  EXPECT_FALSE(si->isValid(state.get()));
  EXPECT_EQ(checker.stateChecks(), 1u);
}

class OmplAdapters : public ::testing::Test {
 protected:
  const imp::Scene<2> scene{"adapter", {{-4, -3}, {9, 5}}, {0, 0}, {8, 0},
                            {{{1, -1}, {2, 1}}, {{1, 1.01}, {2, 3}}}};
  imp::CollisionChecker<2> checker{scene};
  ob::SpaceInformationPtr si = makeSpaceInformation(scene, checker);
  ob::ScopedState<> start{si}, end{si}, output{si};
};

TEST_F(OmplAdapters, StateQueriesUseSharedChecker) {
  const auto valid = [&](double x, double y) {
    toOmpl(imp::State<2>{x, y}, start.get());
    return si->isValid(start.get());
  };
  EXPECT_TRUE(valid(0, 0));
  EXPECT_TRUE(valid(-4, 5));
  EXPECT_FALSE(valid(1, 0));
  EXPECT_FALSE(valid(1.5, 0));
  EXPECT_FALSE(valid(0, std::nextafter(5.0, 6.0)));
  EXPECT_EQ(checker.stateChecks(), 5u);
  EXPECT_EQ(checker.motionChecks(), 0u);
}

TEST_F(OmplAdapters, ContinuousSegmentsUseOneQueryAndOneOuterCount) {
  const auto motion = [&](imp::State<2> a, imp::State<2> b) {
    toOmpl(a, start.get());
    toOmpl(b, end.get());
    return si->checkMotion(start.get(), end.get());
  };
  EXPECT_TRUE(motion({0, 0}, {0, 1}));
  EXPECT_FALSE(motion(scene.start, scene.goal));
  EXPECT_FALSE(motion({0, 0}, {2, -2}));  // Touches only the corner (1, -1)
  EXPECT_TRUE(motion({0, 1.005}, {8, 1.005}));
  EXPECT_TRUE(motion(scene.start, scene.start));
  EXPECT_EQ(checker.motionChecks(), 5u);
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(si->getMotionValidator()->getValidMotionCount(), 3u);
  EXPECT_EQ(si->getMotionValidator()->getInvalidMotionCount(), 2u);
}

TEST_F(OmplAdapters, ValidMotionPreservesLastValidSentinels) {
  toOmpl(scene.start, start.get());
  toOmpl(imp::State<2>{0, 2}, end.get());
  toOmpl(scene.goal, output.get());
  std::pair<ob::State*, double> last{output.get(), -7.5};
  EXPECT_TRUE(si->checkMotion(start.get(), end.get(), last));
  EXPECT_EQ(last.first, output.get());
  EXPECT_EQ(last.second, -7.5);
  EXPECT_EQ(fromOmpl<2>(output.get()), scene.goal);
  EXPECT_EQ(checker.motionChecks(), 1u);
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(si->getMotionValidator()->getValidMotionCount(), 1u);
  EXPECT_EQ(si->getMotionValidator()->getInvalidMotionCount(), 0u);
}

TEST_F(OmplAdapters, FindsPrefixBeforeFirstObstacleWithNullOrAliasedOutput) {
  imp::CollisionChecker<2> oracle(scene);
  ob::State* destinations[] = {output.get(), nullptr, start.get(), end.get()};
  for (auto* destination : destinations) {
    toOmpl(scene.start, start.get());
    toOmpl(scene.goal, end.get());
    std::pair<ob::State*, double> last{destination, -1};
    const auto before = checker.motionChecks();
    ASSERT_FALSE(si->checkMotion(start.get(), end.get(), last));
    // The first obstacle starts at t = 1/8 and the midpoint is already beyond it
    EXPECT_LT(last.second, 0.125);
    EXPECT_NEAR(last.second, 0.125, std::numeric_limits<double>::epsilon());
    const imp::State<2> expected{8 * last.second, 0};
    EXPECT_TRUE(oracle.isMotionValid(scene.start, expected));
    EXPECT_EQ(last.first, destination);
    if (destination) {
      const auto prefix = fromOmpl<2>(destination);
      EXPECT_EQ(prefix, expected);
      EXPECT_TRUE(oracle.isMotionValid(scene.start, prefix));
    }
    if (destination != start.get()) {
      EXPECT_EQ(fromOmpl<2>(start.get()), scene.start);
    }
    if (destination != end.get()) {
      EXPECT_EQ(fromOmpl<2>(end.get()), scene.goal);
    }
    EXPECT_EQ(checker.motionChecks() - before, 1u + std::numeric_limits<double>::digits);
  }
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(si->getMotionValidator()->getValidMotionCount(), 0u);
  EXPECT_EQ(si->getMotionValidator()->getInvalidMotionCount(), 4u);
}

TEST_F(OmplAdapters, ReturnsStartWhenNoPositivePrefixWasConfirmed) {
  const imp::State<2> adjacent{std::nextafter(1.0, 0.0), 0};
  toOmpl(adjacent, start.get());
  toOmpl(scene.goal, end.get());
  toOmpl(scene.goal, output.get());
  std::pair<ob::State*, double> last{output.get(), -1};
  ASSERT_FALSE(si->checkMotion(start.get(), end.get(), last));
  EXPECT_EQ(last.second, 0.0);
  const auto prefix = fromOmpl<2>(output.get());
  EXPECT_EQ(prefix, adjacent);
  imp::CollisionChecker<2> oracle(scene);
  EXPECT_TRUE(oracle.isMotionValid(adjacent, prefix));
  EXPECT_EQ(checker.stateChecks(), 0u);
  EXPECT_EQ(si->getMotionValidator()->getInvalidMotionCount(), 1u);
}
}  // namespace
