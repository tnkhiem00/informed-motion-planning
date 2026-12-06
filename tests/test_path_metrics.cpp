#include "imp/path_metrics.hpp"

#include <gtest/gtest.h>
#include <limits>

TEST(PathMetrics, ComputesPolylineLengthClearanceAndBends) {
  std::vector<imp::State<2>> path{{0.0, 0.0}, {1.0, 0.0}, {1.0, 1.0}};
  const auto m = imp::pathMetrics<2>(path, [](const auto& q) { return 10.0 - q.norm(); }, 0.25);
  EXPECT_NEAR(m.length, 2.0, 1e-12);
  EXPECT_NEAR(m.smoothness, std::acos(-1.0) * std::acos(-1.0) / 4.0, 1e-12);
  EXPECT_NEAR(m.clearance, 10.0 - std::sqrt(2.0), 1e-12);
}

TEST(PathMetrics, EmptyAndSinglePointPaths) {
  const auto empty = imp::pathMetrics<2>(std::vector<imp::State<2>>{}, [](const auto&) { return 3.0; }, 0.1);
  EXPECT_EQ(empty.length, 0.0);
  EXPECT_TRUE(std::isinf(empty.clearance));
  const auto one = imp::pathMetrics<2>(std::vector<imp::State<2>>{{2.0, 3.0}}, [](const auto&) { return 4.0; }, 0.1);
  EXPECT_EQ(one.length, 0.0);
  EXPECT_EQ(one.clearance, 4.0);
  EXPECT_EQ(one.smoothness, 0.0);
}

TEST(PathMetrics, RejectsInvalidSamplingStep) {
  EXPECT_THROW(imp::pathMetrics<2>(std::vector<imp::State<2>>{}, [](const auto&) { return 0.0; }, 0.0), std::invalid_argument);
  EXPECT_THROW(imp::pathMetrics<2>(std::vector<imp::State<2>>{}, [](const auto&) { return 0.0; },
                                   std::numeric_limits<double>::infinity()), std::invalid_argument);
  EXPECT_THROW(imp::pathMetrics<2>(std::vector<imp::State<2>>{}, [](const auto&) { return 0.0; },
                                   std::numeric_limits<double>::quiet_NaN()), std::invalid_argument);
}

TEST(PathMetrics, RejectsSamplingStepThatWouldOverflowOrExplodeWork) {
  const std::vector<imp::State<2>> path{{0.0, 0.0}, {1.0, 0.0}};
  const auto clearance = [](const auto&) { return 1.0; };
  EXPECT_THROW(imp::pathMetrics<2>(path, clearance, 5e-324), std::invalid_argument);
  EXPECT_THROW(imp::pathMetrics<2>(path, clearance, 1e-8), std::invalid_argument);
}
