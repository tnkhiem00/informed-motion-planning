#include "imp/scene.hpp"

#include <sstream>
#include <string>

#include <gtest/gtest.h>

using imp::Scene;
using imp::SceneError;

namespace {

const std::string kData = IMP_TEST_DATA_DIR;

template <int D>
Scene<D> parseText(const std::string& text) {
  std::istringstream in(text);
  return Scene<D>::parse(in, "t.scene");
}

// Expects parsing to fail with a message containing `expected`.
template <int D>
void expectError(const std::string& text, const std::string& expected) {
  try {
    parseText<D>(text);
    ADD_FAILURE() << "expected SceneError containing \"" << expected << "\"";
  } catch (const SceneError& e) {
    EXPECT_NE(std::string(e.what()).find(expected), std::string::npos)
        << "message was: " << e.what();
  }
}

const char* kHeader2d = "dim 2\nbounds 0 0 10 10\nstart 1 1\ngoal 9 9\n";

}  // namespace

// ---------------------------------------------------------------- valid files

TEST(Scene, LoadsDesignExample2d) {
  const auto s = Scene<2>::load(kData + "/example_2d.scene");
  EXPECT_EQ(s.id, "example_2d");
  EXPECT_EQ(s.bounds.lo, imp::State<2>(0, 0));
  EXPECT_EQ(s.bounds.hi, imp::State<2>(100, 100));
  EXPECT_EQ(s.start, imp::State<2>(5, 5));
  EXPECT_EQ(s.goal, imp::State<2>(95, 95));
  ASSERT_EQ(s.boxes.size(), 2u);
  EXPECT_EQ(s.boxes[0].lo, imp::State<2>(10, 10));
  EXPECT_EQ(s.boxes[0].hi, imp::State<2>(20, 40));
  EXPECT_EQ(s.boxes[1].lo, imp::State<2>(30, 0));
  EXPECT_EQ(s.boxes[1].hi, imp::State<2>(35, 60));
}

TEST(Scene, Loads3dAnd4d) {
  const auto s3 = Scene<3>::load(kData + "/example_3d.scene");
  EXPECT_EQ(s3.goal, imp::State<3>(9, 9, 9));
  ASSERT_EQ(s3.boxes.size(), 1u);
  EXPECT_EQ(s3.boxes[0].hi, imp::State<3>(6, 6, 10));

  const auto s4 = Scene<4>::load(kData + "/example_4d.scene");
  EXPECT_TRUE(s4.boxes.empty());
  EXPECT_DOUBLE_EQ(s4.start[3], -0.5);
  EXPECT_DOUBLE_EQ(s4.bounds.hi[2], 1.0);
}

TEST(Scene, ReadSceneDim) {
  EXPECT_EQ(imp::readSceneDim(kData + "/example_2d.scene"), 2);
  EXPECT_EQ(imp::readSceneDim(kData + "/example_3d.scene"), 3);
  EXPECT_EQ(imp::readSceneDim(kData + "/example_4d.scene"), 4);
}

TEST(Scene, ToleratesCommentsBlankLinesCrlfAndAnyOrder) {
  const auto s = parseText<2>(
      "# header comment\r\n"
      "\r\n"
      "   dim   2   # trailing comment\r\n"
      "box 1 1 2 2\r\n"
      "goal 9 9\r\n"
      "\t start 1e0 1.0\r\n"
      "bounds -0 0 10 10\r\n");
  EXPECT_EQ(s.start, imp::State<2>(1, 1));
  EXPECT_EQ(s.boxes.size(), 1u);
}

TEST(Scene, StartGoalOnBoundaryAreAllowed) {
  const auto s = parseText<2>("dim 2\nbounds 0 0 10 10\nstart 0 0\ngoal 10 10\n");
  EXPECT_EQ(s.goal, imp::State<2>(10, 10));
}

// ---------------------------------------------------------------- errors

TEST(SceneErrors, MissingFile) {
  EXPECT_THROW(Scene<2>::load(kData + "/does_not_exist.scene"), SceneError);
  EXPECT_THROW(imp::readSceneDim(kData + "/does_not_exist.scene"), SceneError);
}

TEST(SceneErrors, DimMismatchReportsLine) {
  try {
    Scene<3>::load(kData + "/example_2d.scene");
    FAIL() << "expected SceneError";
  } catch (const SceneError& e) {
    const std::string msg = e.what();
    EXPECT_NE(msg.find("example_2d.scene:2:"), std::string::npos) << msg;
    EXPECT_NE(msg.find("dim 2"), std::string::npos) << msg;
    EXPECT_NE(msg.find("Scene<3>"), std::string::npos) << msg;
  }
}

TEST(SceneErrors, DimMustComeFirst) {
  expectError<2>("bounds 0 0 1 1\ndim 2\n", "t.scene:1: 'dim' must be the first command");
}

TEST(SceneErrors, BadDimValue) {
  expectError<2>("dim two\n", "t.scene:1: 'dim' must be a positive integer");
  expectError<2>("dim 2.5\n", "t.scene:1: 'dim' must be a positive integer");
  expectError<2>("dim\n", "t.scene:1: 'dim' expects 1 value");
}

TEST(SceneErrors, UnknownCommand) {
  expectError<2>("dim 2\nbounds 0 0 10 10\nsphere 1 1 1\n", "t.scene:3: unknown command 'sphere'");
}

TEST(SceneErrors, WrongArgumentCount) {
  expectError<2>("dim 2\nstart 1 2 3\n", "t.scene:2: 'start' expects 2 values, got 3");
  expectError<2>("dim 2\nbounds 0 0 10\n", "t.scene:2: 'bounds' expects 4 values, got 3");
  expectError<3>("dim 3\nbox 0 0 0 1 1\n", "t.scene:2: 'box' expects 6 values, got 5");
}

TEST(SceneErrors, NonNumericAndNonFinite) {
  expectError<2>("dim 2\ngoal 1 abc\n", "t.scene:2: expected a number, got 'abc'");
  expectError<2>("dim 2\ngoal 1 2x\n", "t.scene:2: expected a number, got '2x'");
  expectError<2>("dim 2\ngoal 1 nan\n", "t.scene:2: number out of range");
  expectError<2>("dim 2\ngoal inf 1\n", "t.scene:2: number out of range");
  expectError<2>("dim 2\ngoal 1e999 1\n", "t.scene:2: number out of range");
}

TEST(SceneErrors, BoxAndBoundsNeedLoLessThanHi) {
  expectError<2>("dim 2\nbounds 0 10 10 10\n", "t.scene:2: 'bounds' needs lo < hi");
  expectError<2>(std::string(kHeader2d) + "box 5 5 4 6\n", "t.scene:5: 'box' needs lo < hi");
}

TEST(SceneErrors, Duplicates) {
  expectError<2>("dim 2\ndim 2\n", "t.scene:2: duplicate 'dim'");
  expectError<2>(std::string(kHeader2d) + "start 2 2\n",
                 "t.scene:5: duplicate 'start' (first at line 3)");
  expectError<2>(std::string(kHeader2d) + "bounds 0 0 1 1\n",
                 "t.scene:5: duplicate 'bounds' (first at line 2)");
}

TEST(SceneErrors, MissingRequiredCommands) {
  expectError<2>("# empty\n", "t.scene: missing 'dim'");
  expectError<2>("dim 2\nstart 1 1\ngoal 2 2\n", "t.scene: missing 'bounds'");
  expectError<2>("dim 2\nbounds 0 0 10 10\ngoal 2 2\n", "t.scene: missing 'start'");
  expectError<2>("dim 2\nbounds 0 0 10 10\nstart 2 2\n", "t.scene: missing 'goal'");
}

TEST(SceneErrors, StartGoalOutsideBounds) {
  expectError<2>("dim 2\nbounds 0 0 10 10\nstart 11 1\ngoal 9 9\n",
                 "t.scene:3: 'start' is outside 'bounds'");
  expectError<2>("dim 2\ngoal 9 -1\nbounds 0 0 10 10\nstart 1 1\n",
                 "t.scene:2: 'goal' is outside 'bounds'");
}
