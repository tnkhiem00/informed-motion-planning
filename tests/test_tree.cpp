// Keep assert() live in this TU even in Release builds (the default), so the
// cycle-guard death test below always runs. Must precede every include.
#undef NDEBUG

#include "imp/tree.hpp"

#include <algorithm>
#include <cmath>
#include <random>
#include <type_traits>
#include <vector>

#include <gtest/gtest.h>

namespace {

template <typename T>
class TreeTyped : public ::testing::Test {};
using Dims = ::testing::Types<std::integral_constant<int, 2>,
                              std::integral_constant<int, 3>,
                              std::integral_constant<int, 4>>;
TYPED_TEST_SUITE(TreeTyped, Dims);

// Point at (x, 0, ...) so distances are easy to reason about.
template <int D>
imp::State<D> at(double x) {
  imp::State<D> s = imp::State<D>::Zero();
  s[0] = x;
  return s;
}

}  // namespace

TYPED_TEST(TreeTyped, RootInit) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  EXPECT_EQ(t.size(), 1);
  EXPECT_EQ(t.parent(0), -1);
  EXPECT_EQ(t.cost(0), 0.0);
  EXPECT_TRUE(t.children(0).empty());
}

TYPED_TEST(TreeTyped, AddSetsCost) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  EXPECT_EQ(t.add(at<D>(3.0), 0), 1);
  EXPECT_DOUBLE_EQ(t.cost(1), 3.0);
  EXPECT_EQ(t.parent(1), 0);
  EXPECT_EQ(t.children(0), std::vector<int>{1});
  EXPECT_EQ(t.add(at<D>(7.0), 1), 2);
  EXPECT_DOUBLE_EQ(t.cost(2), 7.0);
}

TYPED_TEST(TreeTyped, PathToRoot) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  t.add(at<D>(3.0), 0);
  t.add(at<D>(7.0), 1);
  auto path = t.pathToRoot(2);
  ASSERT_EQ(path.size(), 3u);
  EXPECT_EQ(path.front(), t.state(2));
  EXPECT_EQ(path.back(), t.state(0));
  double len = 0;
  for (size_t i = 0; i + 1 < path.size(); ++i)
    len += imp::distance<D>(path[i], path[i + 1]);
  EXPECT_DOUBLE_EQ(len, t.cost(2));
  EXPECT_EQ(t.pathToRoot(0).size(), 1u);
}

namespace {

// Re-parent v under p with the cost the caller (RRT*) would compute.
template <int D>
void reparent(imp::Tree<D>& t, int v, int p) {
  t.changeParent(v, p, t.cost(p) + imp::distance<D>(t.state(v), t.state(p)));
}

template <int D>
bool isDescendant(const imp::Tree<D>& t, int node, int ancestor) {
  for (; node != -1; node = t.parent(node))
    if (node == ancestor) return true;
  return false;
}

template <int D>
void checkInvariants(const imp::Tree<D>& t) {
  ASSERT_EQ(t.cost(0), 0.0);
  for (int v = 0; v < t.size(); ++v) {
    // No cycle: the root is reached within size() steps.
    int steps = 0, u = v;
    while (u != 0 && steps <= t.size()) { u = t.parent(u); ++steps; }
    ASSERT_EQ(u, 0) << "cycle or broken link at node " << v;
    if (v == 0) continue;
    const int p = t.parent(v);
    const double expected = t.cost(p) + imp::distance<D>(t.state(v), t.state(p));
    ASSERT_NEAR(t.cost(v), expected, 1e-9 * std::max(1.0, expected));
    const auto& ch = t.children(p);
    ASSERT_EQ(std::count(ch.begin(), ch.end(), v), 1);
  }
}

}  // namespace

// Tree: 0 -> 1 -> 2 -> 3, and 0 -> 4.
TYPED_TEST(TreeTyped, ChangeParentPropagatesToSubtree) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  t.add(at<D>(1.0), 0);
  t.add(at<D>(2.0), 1);
  t.add(at<D>(3.0), 2);
  t.add(at<D>(-5.0), 0);
  const double c2 = t.cost(2), c3 = t.cost(3);
  reparent(t, 2, 4);
  EXPECT_EQ(t.parent(2), 4);
  EXPECT_TRUE(t.children(1).empty());
  EXPECT_EQ(t.children(4), std::vector<int>{2});
  const double delta = t.cost(2) - c2;
  EXPECT_NE(delta, 0.0);
  EXPECT_DOUBLE_EQ(t.cost(3), c3 + delta);
  checkInvariants(t);
}

TYPED_TEST(TreeTyped, ChangeParentSameParentNoDuplicate) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  t.add(at<D>(1.0), 0);
  t.add(at<D>(2.0), 1);
  const double c1 = t.cost(1), c2 = t.cost(2);
  reparent(t, 1, 0);
  EXPECT_EQ(t.children(0), std::vector<int>{1});
  EXPECT_DOUBLE_EQ(t.cost(1), c1);
  EXPECT_DOUBLE_EQ(t.cost(2), c2);
  checkInvariants(t);
}

TYPED_TEST(TreeTyped, ChangeParentLeafAndRootChild) {
  constexpr int D = TypeParam::value;
  imp::Tree<D> t(at<D>(0.0));
  t.add(at<D>(1.0), 0);   // 1: child of root
  t.add(at<D>(2.0), 0);   // 2: child of root
  t.add(at<D>(3.0), 1);   // 3: leaf under 1
  reparent(t, 3, 2);      // leaf
  EXPECT_EQ(t.parent(3), 2);
  reparent(t, 1, 3);      // direct child of root, now under the leaf
  EXPECT_EQ(t.parent(1), 3);
  checkInvariants(t);
}

TYPED_TEST(TreeTyped, ChangeParentRandomInvariants) {
  constexpr int D = TypeParam::value;
  std::mt19937_64 rng(7);
  std::uniform_real_distribution<double> u(0.0, 10.0);
  auto randState = [&] {
    imp::State<D> s;
    for (int i = 0; i < D; ++i) s[i] = u(rng);
    return s;
  };
  imp::Tree<D> t(randState());
  for (int i = 1; i < 1000; ++i)
    t.add(randState(), std::uniform_int_distribution<int>(0, i - 1)(rng));
  for (int k = 0; k < 500; ++k) {
    const int v = std::uniform_int_distribution<int>(1, t.size() - 1)(rng);
    int p;
    do {
      p = std::uniform_int_distribution<int>(0, t.size() - 1)(rng);
    } while (isDescendant(t, p, v));
    reparent(t, v, p);
    checkInvariants(t);
  }
}

TEST(TreeDeep, ChangeParentNoStackOverflow) {
  constexpr int N = 100'000;
  imp::Tree<2> t(at<2>(0.0));
  for (int i = 1; i < N; ++i) t.add(at<2>(static_cast<double>(i)), i - 1);
  const double last = t.cost(N - 1);
  // Node 1 sits at x = 1; move it under the root at an extra cost of 5.
  t.changeParent(1, 0, t.cost(1) + 5.0);
  EXPECT_DOUBLE_EQ(t.cost(N - 1), last + 5.0);
}

TEST(TreeDeathTest, ChangeParentCycleAsserts) {
  imp::Tree<2> t(at<2>(0.0));
  t.add(at<2>(1.0), 0);
  t.add(at<2>(2.0), 1);
  EXPECT_DEATH(t.changeParent(1, 2, 0.0), "");
}
