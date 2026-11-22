#include "imp/tree.hpp"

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
