#include "imp/kdtree.hpp"

#include <algorithm>
#include <random>
#include <type_traits>
#include <vector>

#include <gtest/gtest.h>

namespace {

template <int D>
std::vector<imp::State<D>> randomPoints(int n, double lo, double hi,
                                        std::mt19937_64& rng) {
  std::uniform_real_distribution<double> u(lo, hi);
  std::vector<imp::State<D>> pts(n);
  for (auto& p : pts)
    for (int i = 0; i < D; ++i) p[i] = u(rng);
  return pts;
}

template <int D>
double bruteNearestDist(const std::vector<imp::State<D>>& pts,
                        const imp::State<D>& q) {
  double best = imp::kInf;
  for (const auto& p : pts) best = std::min(best, imp::distance<D>(p, q));
  return best;
}

template <int D>
std::vector<int> bruteNear(const std::vector<imp::State<D>>& pts,
                           const imp::State<D>& q, double r) {
  std::vector<int> out;
  for (int i = 0; i < static_cast<int>(pts.size()); ++i)
    if ((pts[i] - q).squaredNorm() <= r * r) out.push_back(i);
  return out;  // ascending by construction
}

template <typename T>
class KdTreeBrute : public ::testing::Test {};
using Dims = ::testing::Types<std::integral_constant<int, 2>,
                              std::integral_constant<int, 3>,
                              std::integral_constant<int, 4>>;
TYPED_TEST_SUITE(KdTreeBrute, Dims);

}  // namespace

TYPED_TEST(KdTreeBrute, MatchesBruteForce) {
  constexpr int D = TypeParam::value;
  std::mt19937_64 rng(42);
  auto pts = randomPoints<D>(10'000, 0.0, 1.0, rng);
  imp::KdTree<D> tree;
  for (int i = 0; i < static_cast<int>(pts.size()); ++i) tree.insert(pts[i], i);
  EXPECT_EQ(tree.size(), 10'000u);

  auto queries = randomPoints<D>(200, -0.5, 1.5, rng);
  for (const auto& q : queries) {
    EXPECT_DOUBLE_EQ(imp::distance<D>(q, pts[tree.nearest(q)]),
                     bruteNearestDist<D>(pts, q));
    for (double r : {0.0, 0.01, 0.05, 0.2}) {
      std::vector<int> got;
      tree.near(q, r, got);
      std::sort(got.begin(), got.end());
      EXPECT_EQ(got, bruteNear<D>(pts, q, r));
    }
  }
}

TEST(KdTreeEmpty, NearestReturnsMinusOne) {
  imp::KdTree<2> t;
  EXPECT_TRUE(t.empty());
  EXPECT_EQ(t.nearest(imp::State<2>(0.0, 0.0)), -1);
}

TEST(KdTreeEmpty, NearClearsOut) {
  imp::KdTree<2> t;
  std::vector<int> out{7, 8};
  t.near(imp::State<2>(0.0, 0.0), 1.0, out);
  EXPECT_TRUE(out.empty());
}

TEST(KdTreeBasic, SinglePoint) {
  imp::KdTree<2> t;
  imp::State<2> p(0.3, 0.4);
  t.insert(p, 5);
  EXPECT_EQ(t.nearest(imp::State<2>(9.0, -9.0)), 5);
  std::vector<int> out;
  t.near(p, 0.0, out);
  EXPECT_EQ(out, std::vector<int>{5});
}

TEST(KdTreeDuplicates, NearZeroReturnsAllIds) {
  std::mt19937_64 rng(42);
  auto pts = randomPoints<3>(110, 0.0, 1.0, rng);
  imp::State<3> p(0.5, 0.5, 0.5);
  for (int i = 0; i < 10; ++i) pts[i] = p;
  imp::KdTree<3> t;
  for (int i = 0; i < static_cast<int>(pts.size()); ++i) t.insert(pts[i], i);
  std::vector<int> out;
  t.near(p, 0.0, out);
  std::sort(out.begin(), out.end());
  EXPECT_EQ(out, (std::vector<int>{0, 1, 2, 3, 4, 5, 6, 7, 8, 9}));
  int id = t.nearest(p);
  ASSERT_GE(id, 0);
  EXPECT_LT(id, 10);
  EXPECT_EQ(imp::distance<3>(p, pts[id]), 0.0);
}

TYPED_TEST(KdTreeBrute, MatchesBruteForceAcrossRebuilds) {
  constexpr int D = TypeParam::value;
  std::mt19937_64 rng(7);
  auto pts = randomPoints<D>(10'000, 0.0, 1.0, rng);
  auto queries = randomPoints<D>(50, -0.5, 1.5, rng);
  imp::KdTree<D> tree;
  std::vector<imp::State<D>> inserted;
  for (int i = 0; i < static_cast<int>(pts.size()); ++i) {
    tree.insert(pts[i], i);
    inserted.push_back(pts[i]);
    const int n = i + 1;
    if (n != 8192 && n != 9000 && n != 10'000) continue;
    for (const auto& q : queries) {
      EXPECT_DOUBLE_EQ(imp::distance<D>(q, inserted[tree.nearest(q)]),
                       bruteNearestDist<D>(inserted, q));
      for (double r : {0.0, 0.05, 0.2}) {
        std::vector<int> got;
        tree.near(q, r, got);
        std::sort(got.begin(), got.end());
        EXPECT_EQ(got, bruteNear<D>(inserted, q, r));
      }
    }
  }
}

TYPED_TEST(KdTreeBrute, DepthIsLogarithmicAfterRebuild) {
  constexpr int D = TypeParam::value;
  imp::KdTree<D> tree;
  for (int i = 0; i < 8192; ++i) {
    imp::State<D> p = imp::State<D>::Zero();
    p[0] = i;
    tree.insert(p, i);
  }
  EXPECT_LE(tree.depth(), 2u * 14u);
}

TEST(KdTreeBasic, NearClearsStaleOut) {
  imp::KdTree<2> t;
  t.insert(imp::State<2>(0.0, 0.0), 1);
  std::vector<int> out{7, 8, 9};
  t.near(imp::State<2>(5.0, 5.0), 0.1, out);
  EXPECT_TRUE(out.empty());
}

TEST(KdTreeBasic, RebuildEmptyAndSingle) {
  imp::KdTree<2> t;
  t.rebuild();
  EXPECT_TRUE(t.empty());
  EXPECT_EQ(t.depth(), 0u);
  t.insert(imp::State<2>(0.3, 0.4), 5);
  t.rebuild();
  EXPECT_EQ(t.size(), 1u);
  EXPECT_EQ(t.depth(), 1u);
  EXPECT_EQ(t.nearest(imp::State<2>(9.0, 9.0)), 5);
}

TEST(KdTreeDuplicates, NearZeroAfterRebuild) {
  std::mt19937_64 rng(3);
  auto pts = randomPoints<3>(1000, 0.0, 1.0, rng);
  imp::State<3> p(0.5, 0.5, 0.5);
  imp::KdTree<3> t;
  int next = 0;
  for (int i = 0; i < 1000; ++i) {
    if (i % 20 == 0) t.insert(p, next++);  // ids 0..49
    t.insert(pts[i], 1000 + i);
  }
  t.rebuild();
  std::vector<int> out;
  t.near(p, 0.0, out);
  std::sort(out.begin(), out.end());
  ASSERT_EQ(out.size(), 50u);
  for (int i = 0; i < 50; ++i) EXPECT_EQ(out[i], i);
}
