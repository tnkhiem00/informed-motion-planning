#include "imp/sampler.hpp"

#include <cmath>
#include <cstdint>
#include <iostream>
#include <random>
#include <type_traits>

#include <gtest/gtest.h>

using imp::Box;
using imp::HyperellipsoidSampler;
using imp::State;
using imp::UniformSampler;

namespace {

// Uniformity checks (design §I.8, AS08 DoD): kN samples from seed kSeed. A
// fraction p estimated from kN samples has σ = sqrt(p(1−p)/kN) ≤ 0.0016, so
// kTol = 0.01 is > 6σ — a correct sampler never fails, a wrong one (e.g. radius
// U instead of U^{1/D}, or a missing rotation) is off by far more.
constexpr int kN = 100000;
constexpr std::uint64_t kSeed = 20261123;
constexpr double kTol = 0.01;
// ‖x − x_s‖ + ‖x_g − x‖ ≤ c_best holds up to floating-point rounding.
constexpr double kRelEps = 1e-9;

template <int D>
Box<D> box(double lo, double hi) {
  return {State<D>::Constant(lo), State<D>::Constant(hi)};
}

template <int D>
double focalSum(const State<D>& x, const State<D>& s, const State<D>& g) {
  return (x - s).norm() + (g - x).norm();
}

// Coordinates of x in the ellipsoid frame, computed only from the geometry (not
// from the sampler internals): t along start→goal, p = distance from that axis.
template <int D>
struct EllipseFrame {
  State<D> center, a1;
  double r1, r2;

  EllipseFrame(const State<D>& s, const State<D>& g, double c) {
    const double cMin = (g - s).norm();
    center = (s + g) / 2.0;
    a1 = (g - s) / cMin;
    r1 = c / 2.0;
    r2 = std::sqrt(c * c - cMin * cMin) / 2.0;
  }
  double along(const State<D>& x) const { return (x - center).dot(a1); }
  double across(const State<D>& x) const {
    const State<D> v = x - center;
    return (v - v.dot(a1) * a1).norm();
  }
  // ‖L⁻¹ Cᵀ (x − center)‖: 1 on the ellipsoid surface.
  double radius(const State<D>& x) const {
    return std::hypot(along(x) / r1, across(x) / r2);
  }
};

template <typename T>
class SamplerTest : public ::testing::Test {};

using Dims = ::testing::Types<std::integral_constant<int, 2>, std::integral_constant<int, 3>,
                              std::integral_constant<int, 4>>;
TYPED_TEST_SUITE(SamplerTest, Dims);

}  // namespace

// ---------------------------------------------------------------- uniform

TYPED_TEST(SamplerTest, UniformStaysInBoundsAndIsUniform) {
  constexpr int D = TypeParam::value;
  Box<D> b;
  for (int i = 0; i < D; ++i) {
    b.lo[i] = -1.0 - i;
    b.hi[i] = 2.0 + 3 * i;
  }
  UniformSampler<D> s(b, b.hi, 0.0);
  std::mt19937_64 rng(kSeed);

  State<D> below = State<D>::Zero();
  for (int k = 0; k < kN; ++k) {
    const State<D> x = s.sample(rng);
    ASSERT_TRUE(s.inBounds(x)) << x.transpose();
    for (int i = 0; i < D; ++i) below[i] += x[i] < (b.lo[i] + b.hi[i]) / 2.0;
  }
  for (int i = 0; i < D; ++i) EXPECT_NEAR(below[i] / kN, 0.5, kTol) << "axis " << i;
}

TYPED_TEST(SamplerTest, GoalBiasFrequency) {
  constexpr int D = TypeParam::value;
  const State<D> start = State<D>::Constant(1.0), goal = State<D>::Constant(9.0);
  UniformSampler<D> u(box<D>(0, 10), goal, 0.2);
  HyperellipsoidSampler<D> h(box<D>(0, 10), start, goal, 0.2);
  h.setCost(1.1 * h.cMin());
  std::mt19937_64 rng(kSeed);

  int uGoal = 0, hGoal = 0;
  for (int k = 0; k < kN; ++k) {
    uGoal += u.sample(rng) == goal;
    hGoal += h.sample(rng) == goal;
  }
  EXPECT_NEAR(static_cast<double>(uGoal) / kN, 0.2, kTol);
  EXPECT_NEAR(static_cast<double>(hGoal) / kN, 0.2, kTol);
}

// ---------------------------------------------------------------- informed: DoD

// 100% of kN samples lie in X and in the informed set, for a diagonal
// (non axis-aligned) start→goal, both sampling branches.
TYPED_TEST(SamplerTest, InformedSamplesInBoundsAndInEllipsoid) {
  constexpr int D = TypeParam::value;
  const State<D> start = State<D>::Constant(2.0), goal = State<D>::Constant(7.0);
  HyperellipsoidSampler<D> h(box<D>(0, 10), start, goal, 0.0);
  UniformSampler<D> boundsCheck(box<D>(0, 10), goal, 0.0);

  for (double factor : {1.01, 1.3, 2.0, 10.0}) {
    const double c = factor * h.cMin();
    h.setCost(c);
    std::mt19937_64 rng(kSeed);
    for (int k = 0; k < kN; ++k) {
      const State<D> x = h.sample(rng);
      ASSERT_TRUE(x.allFinite());
      ASSERT_TRUE(boundsCheck.inBounds(x)) << "factor " << factor << ": " << x.transpose();
      ASSERT_LE(focalSum<D>(x, start, goal), c * (1 + kRelEps)) << "factor " << factor;
    }
  }
}

TYPED_TEST(SamplerTest, BothSamplingBranchesAreUsed) {
  constexpr int D = TypeParam::value;
  HyperellipsoidSampler<D> h(box<D>(0, 10), State<D>::Constant(2.0), State<D>::Constant(7.0), 0);
  EXPECT_FALSE(h.samplesEllipsoidDirectly());  // no solution yet
  h.setCost(1.3 * h.cMin());
  EXPECT_TRUE(h.samplesEllipsoidDirectly());   // small ellipsoid → sample it directly
  h.setCost(10.0 * h.cMin());
  EXPECT_FALSE(h.samplesEllipsoidDirectly());  // ellipsoid ⊇ X → sample X, reject
}

// Uniform inside the ellipsoid (fully inside X, so no clipping): half along the
// major axis ≈ 0.5, half across ≈ 0.5, inner ellipsoid of half size ≈ 0.5^D.
TYPED_TEST(SamplerTest, InformedIsUniformInsideEllipsoid) {
  constexpr int D = TypeParam::value;
  const State<D> start = State<D>::Constant(3.0), goal = State<D>::Constant(7.0);
  HyperellipsoidSampler<D> h(box<D>(0, 10), start, goal, 0.0);
  const double c = 1.2 * h.cMin();
  h.setCost(c);
  ASSERT_TRUE(h.samplesEllipsoidDirectly());
  const EllipseFrame<D> f(start, goal, c);
  // Choose a "side" direction orthogonal to a1 for the transverse half test.
  State<D> side = State<D>::Zero();
  side[0] = 1.0;
  side[1] = -1.0;
  side.normalize();

  std::mt19937_64 rng(kSeed);
  int halfMajor = 0, halfSide = 0, inner = 0;
  for (int k = 0; k < kN; ++k) {
    const State<D> x = h.sample(rng);
    ASSERT_LE(f.radius(x), 1.0 + kRelEps);
    halfMajor += f.along(x) > 0;
    halfSide += (x - f.center).dot(side) > 0;
    inner += f.radius(x) <= 0.5;
  }
  const double pMajor = static_cast<double>(halfMajor) / kN;
  const double pSide = static_cast<double>(halfSide) / kN;
  const double pInner = static_cast<double>(inner) / kN;
  std::cout << "[sampler] D=" << D << " N=" << kN << " seed=" << kSeed << " tol=" << kTol
            << " half_major=" << pMajor << " half_side=" << pSide << " inner=" << pInner
            << " (expected " << std::pow(0.5, D) << ")\n";
  EXPECT_NEAR(pMajor, 0.5, kTol);
  EXPECT_NEAR(pSide, 0.5, kTol);
  EXPECT_NEAR(pInner, std::pow(0.5, D), kTol);
}

// Ellipsoid larger than X: result must be uniform on X (here X ⊂ ellipsoid).
TYPED_TEST(SamplerTest, LargeCostIsUniformOnBox) {
  constexpr int D = TypeParam::value;
  HyperellipsoidSampler<D> h(box<D>(0, 10), State<D>::Constant(2.0), State<D>::Constant(7.0), 0);
  h.setCost(50.0);  // every point of [0,10]^D has focal sum ≤ 2·10·√D ≤ 40 < 50
  std::mt19937_64 rng(kSeed);
  State<D> below = State<D>::Zero();
  for (int k = 0; k < kN; ++k) {
    const State<D> x = h.sample(rng);
    for (int i = 0; i < D; ++i) below[i] += x[i] < 5.0;
  }
  for (int i = 0; i < D; ++i) EXPECT_NEAR(below[i] / kN, 0.5, kTol) << "axis " << i;
}

// ---------------------------------------------------------------- determinism

TYPED_TEST(SamplerTest, BeforeSolutionMatchesUniformSampler) {
  constexpr int D = TypeParam::value;
  const auto b = box<D>(0, 10);
  const State<D> start = State<D>::Constant(1.0), goal = State<D>::Constant(9.0);
  UniformSampler<D> u(b, goal, 0.05);
  HyperellipsoidSampler<D> h(b, start, goal, 0.05);
  std::mt19937_64 r1(kSeed), r2(kSeed);
  for (int k = 0; k < 1000; ++k) ASSERT_EQ(u.sample(r1), h.sample(r2)) << "sample " << k;

  h.setCost(1.5 * h.cMin());
  h.setCost(imp::kInf);  // back to "no solution"
  EXPECT_FALSE(h.hasSolution());
  for (int k = 0; k < 1000; ++k) ASSERT_EQ(u.sample(r1), h.sample(r2)) << "sample " << k;
}

TYPED_TEST(SamplerTest, SameSeedSameSequence) {
  constexpr int D = TypeParam::value;
  const auto b = box<D>(0, 10);
  const State<D> start = State<D>::Constant(2.0), goal = State<D>::Constant(7.0);
  HyperellipsoidSampler<D> h(b, start, goal, 0.05);
  h.setCost(1.3 * h.cMin());

  std::mt19937_64 a(kSeed), same(kSeed), other(kSeed + 1);
  bool differs = false;
  for (int k = 0; k < 1000; ++k) {
    const State<D> x = h.sample(a);
    ASSERT_EQ(x, h.sample(same)) << "sample " << k;
    differs |= x != h.sample(other);
  }
  EXPECT_TRUE(differs);
}

// ---------------------------------------------------------------- degenerate

TYPED_TEST(SamplerTest, DegenerateCostEqualsCMinGivesSegment) {
  constexpr int D = TypeParam::value;
  const State<D> start = State<D>::Constant(2.0), goal = State<D>::Constant(7.0);
  HyperellipsoidSampler<D> h(box<D>(0, 10), start, goal, 0.0);
  h.setCost(h.cMin());
  std::mt19937_64 rng(kSeed);
  for (int k = 0; k < 10000; ++k) {
    const State<D> x = h.sample(rng);
    ASSERT_TRUE(x.allFinite());
    ASSERT_LE(focalSum<D>(x, start, goal), h.cMin() * (1 + kRelEps));
  }
}

TYPED_TEST(SamplerTest, CostBelowCMinIsClampedNotNaN) {
  constexpr int D = TypeParam::value;
  HyperellipsoidSampler<D> h(box<D>(0, 10), State<D>::Constant(2.0), State<D>::Constant(7.0), 0);
  h.setCost(h.cMin() * (1 - 1e-12));  // rounding error from the planner
  EXPECT_EQ(h.cost(), h.cMin());
  h.setCost(-1.0);
  EXPECT_EQ(h.cost(), h.cMin());
  std::mt19937_64 rng(kSeed);
  for (int k = 0; k < 1000; ++k) ASSERT_TRUE(h.sample(rng).allFinite());
}

TYPED_TEST(SamplerTest, StartEqualsGoalGivesBall) {
  constexpr int D = TypeParam::value;
  const State<D> p = State<D>::Constant(5.0);
  HyperellipsoidSampler<D> h(box<D>(0, 10), p, p, 0.0);
  EXPECT_EQ(h.cMin(), 0.0);
  h.setCost(2.0);  // ball of radius 1 around p
  std::mt19937_64 rng(kSeed);
  for (int k = 0; k < 10000; ++k) {
    const State<D> x = h.sample(rng);
    ASSERT_TRUE(x.allFinite());
    ASSERT_LE((x - p).norm(), 1.0 + kRelEps);
  }
  h.setCost(0.0);  // zero-size ellipsoid: every sample is p
  for (int k = 0; k < 100; ++k) ASSERT_TRUE(h.sample(rng).isApprox(p));
}

TYPED_TEST(SamplerTest, NaNCostMeansNoSolution) {
  constexpr int D = TypeParam::value;
  HyperellipsoidSampler<D> h(box<D>(0, 10), State<D>::Constant(2.0), State<D>::Constant(7.0), 0);
  h.setCost(std::nan(""));
  EXPECT_FALSE(h.hasSolution());
  std::mt19937_64 rng(kSeed);
  for (int k = 0; k < 1000; ++k) ASSERT_TRUE(h.sample(rng).allFinite());
}

// ---------------------------------------------------------------- measure

TEST(Sampler, UnitBallVolume) {
  const double pi = std::acos(-1.0);
  EXPECT_NEAR(imp::unitBallVolume(2), pi, 1e-12);
  EXPECT_NEAR(imp::unitBallVolume(3), 4.0 * pi / 3.0, 1e-12);
  EXPECT_NEAR(imp::unitBallVolume(4), pi * pi / 2.0, 1e-12);
}

TEST(Sampler, EllipseMeasure2d) {
  HyperellipsoidSampler<2> h(box<2>(0, 100), State<2>(0, 0), State<2>(6, 8), 0.0);  // c_min = 10
  EXPECT_EQ(h.measure(), imp::kInf);
  h.setCost(12.5);  // r1 = 6.25, r2 = sqrt(12.5² − 10²)/2 = 3.75
  EXPECT_NEAR(h.measure(), std::acos(-1.0) * 6.25 * 3.75, 1e-9);
  EXPECT_DOUBLE_EQ(h.boxMeasure(), 100.0 * 100.0);
}
