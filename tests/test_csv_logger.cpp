#include "imp/bench.hpp"
#include "imp/csv_logger.hpp"

#include <gtest/gtest.h>

#include <cmath>
#include <iomanip>
#include <limits>
#include <locale>
#include <sstream>
#include <string>
#include <type_traits>

namespace {
using namespace imp::bench;

// Verify the hand-off signatures without requiring a linked runner or planner
static_assert(std::is_same_v<decltype(&runBenchmark),
                             RunResult (*)(const BenchConfig&, const Backends&, Now)>);
static_assert(std::is_same_v<decltype(Backends::select4), ExecutePlanner<4> (*)(PlannerId)>);
static_assert(std::is_same_v<ExecutePlanner<3>, void (*)(PlannerContext<3>&)>);
static_assert(std::is_same_v<decltype(PlannerContext<2>::checker), imp::CollisionChecker<2>&>);
static_assert(std::is_abstract_v<RunControl> && std::is_abstract_v<TreeEvents<2>>);

constexpr char header[] = "planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,"
                          "clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb\n";

CsvRow solvedRow() {
  return {PlannerId::rrt_star, "hall", 3, 17, 23, 41, 12.5,
          PathQuality{10.25, 0.75, 1.5}, 56, 31, 4096};
}

TEST(CsvLogger, WritesExactHeaderOnConstruction) {
  std::ostringstream out;
  CsvLogger logger(out);
  EXPECT_EQ(out.str(), header);
}

TEST(CsvLogger, WritesMultipleRowsInFieldOrderWithAllPlannerIds) {
  std::ostringstream out;
  CsvLogger logger(out);
  CsvRow row = solvedRow();
  logger.write(row);
  row.planner = PlannerId::informed_rrt_star;
  logger.write(row);
  row.planner = PlannerId::ompl_rrtconnect;
  logger.write(row);
  EXPECT_EQ(out.str(), std::string(header) +
      "rrt_star,hall,3,17,23,41,12.5,10.25,0.75,1.5,56,31,4096\n"
      "informed_rrt_star,hall,3,17,23,41,12.5,10.25,0.75,1.5,56,31,4096\n"
      "ompl_rrtconnect,hall,3,17,23,41,12.5,10.25,0.75,1.5,56,31,4096\n");
}

TEST(CsvLogger, DistinguishesUnsolvedAndUnavailableFromObservedZero) {
  std::ostringstream out;
  CsvLogger logger(out);
  CsvRow row{PlannerId::ompl_rrtconnect, "open", 2, 0, 0, std::nullopt, 0,
             std::nullopt, std::nullopt, std::nullopt, std::nullopt};
  logger.write(row);
  row.iter = row.nodes_expanded = row.collision_checks = row.peak_memory_kb = 0;
  row.best = PathQuality{0, 0, 0};
  logger.write(row);
  row.iter.reset();
  row.nodes_expanded.reset();
  logger.write(row);
  EXPECT_EQ(out.str(), std::string(header) +
      "ompl_rrtconnect,open,2,0,0,,0,inf,,,,,\n"
      "ompl_rrtconnect,open,2,0,0,0,0,0,0,0,0,0,0\n"
      "ompl_rrtconnect,open,2,0,0,,0,0,0,0,0,,0\n");
}

TEST(CsvLogger, QuotesSceneIdAndDoublesEmbeddedQuotes) {
  std::ostringstream out;
  CsvLogger logger(out);
  auto row = solvedRow();
  row.scene_id = "map,\"A\"\r\nlevel";
  logger.write(row);
  EXPECT_EQ(out.str(), std::string(header) +
      "rrt_star,\"map,\"\"A\"\"\r\nlevel\",3,17,23,41,12.5,10.25,0.75,1.5,56,31,4096\n");
}

class CommaDecimal : public std::numpunct<char> {
  char do_decimal_point() const override { return ','; }
};

TEST(CsvLogger, FiniteDoublesRoundTripIndependentlyOfStreamFormatting) {
  std::ostringstream out;
  const std::locale custom(std::locale::classic(), new CommaDecimal);
  out.imbue(custom);
  out << std::hex << std::fixed << std::setprecision(1) << std::setw(5);
  CsvLogger logger(out);
  auto row = solvedRow();
  row.elapsed_ms = std::nextafter(1.0, 2.0);
  row.best = PathQuality{std::numeric_limits<double>::max(),
                         std::numeric_limits<double>::denorm_min(), 1.0 / 3.0};
  logger.write(row);

  std::istringstream csv(out.str());
  std::string field;
  ASSERT_TRUE(std::getline(csv, field));  // header
  for (int i = 0; i < 6; ++i) ASSERT_TRUE(std::getline(csv, field, ','));
  for (double expected : {row.elapsed_ms, row.best->length, row.best->clearance,
                          row.best->smoothness}) {
    ASSERT_TRUE(std::getline(csv, field, ','));
    std::istringstream number(field);
    number.imbue(std::locale::classic());
    double actual = 0;
    ASSERT_TRUE(number >> actual);
    EXPECT_TRUE(number.eof());
    EXPECT_EQ(actual, expected);
  }
  EXPECT_EQ(out.getloc(), custom);
  EXPECT_EQ(out.precision(), 1);
  EXPECT_EQ(out.width(), 5);
}

TEST(CsvLogger, RejectsInvalidPlannerAndNonFiniteMeasurementsBeforeWritingRow) {
  std::ostringstream out;
  CsvLogger logger(out);
  auto row = solvedRow();
  row.planner = static_cast<PlannerId>(99);
  EXPECT_THROW(logger.write(row), std::invalid_argument);
  row = solvedRow();
  row.elapsed_ms = std::numeric_limits<double>::quiet_NaN();
  EXPECT_THROW(logger.write(row), std::invalid_argument);
  row = solvedRow();
  row.best->length = std::numeric_limits<double>::infinity();
  EXPECT_THROW(logger.write(row), std::invalid_argument);
  EXPECT_EQ(out.str(), header);
}

TEST(CsvLogger, RejectsNegativeMeasurementsInEveryField) {
  std::ostringstream out;
  CsvLogger logger(out);
  auto row = solvedRow();
  for (double* field : {&row.elapsed_ms, &row.best->length, &row.best->clearance, &row.best->smoothness}) {
    *field = -1;
    EXPECT_THROW(logger.write(row), std::invalid_argument);
    *field = 0;
  }
  EXPECT_EQ(out.str(), header);
}

TEST(BenchmarkMetadata, WritesSortedKeyValueLinesIncludingEmptyAndEqualsValues) {
  std::ostringstream out;
  writeMetadata(out, {{"seed", "0"}, {"iterations", ""}, {"scene_file", "t=a,b.scene"}});
  EXPECT_EQ(out.str(), "iterations=\nscene_file=t=a,b.scene\nseed=0\n");
}

TEST(BenchmarkMetadata, RejectsMalformedKeysAndMultilineValues) {
  std::ostringstream out;
  for (const char* key : {"", "x=y", "x\ry", "x\ny"}) {
    EXPECT_THROW(writeMetadata(out, {{key, "v"}}), std::invalid_argument);
  }
  for (const char* value : {"a\rb", "a\nb"}) {
    EXPECT_THROW(writeMetadata(out, {{"a", "valid"}, {"b", value}}), std::invalid_argument);
  }
  EXPECT_TRUE(out.str().empty());
}

// Return a short write even when the stream was initially healthy
class ShortWriteBuffer : public std::stringbuf {
 public:
  bool reject = false;
 protected:
  std::streamsize xsputn(const char* s, std::streamsize n) override {
    return reject ? 0 : std::stringbuf::xsputn(s, n);
  }
};

TEST(CsvLogger, ReportsHeaderAndRowWriteFailures) {
  ShortWriteBuffer buffer;
  std::ostream out(&buffer);
  buffer.reject = true;
  EXPECT_THROW((void)CsvLogger{out}, std::ios_base::failure);
  out.clear();
  buffer.reject = false;
  CsvLogger logger(out);
  buffer.reject = true;
  EXPECT_THROW(logger.write(solvedRow()), std::ios_base::failure);
}

TEST(BenchmarkMetadata, ReportsOutputFailure) {
  ShortWriteBuffer buffer;
  std::ostream out(&buffer);
  buffer.reject = true;
  EXPECT_THROW(writeMetadata(out, {{"seed", "0"}}), std::ios_base::failure);
}
}  // namespace
