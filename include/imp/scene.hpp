#pragma once

// Scene<D> and the .scene text format (design Part I, §I.3).
//
//   dim 2
//   bounds 0 0 100 100      # lo... hi...
//   start 5 5
//   goal 95 95
//   box 10 10 20 40         # lo... hi...   (zero or more)
//
// One command per line, '#' starts a comment, blank lines are ignored.
// `dim` must be the first command. Every error throws SceneError with a
// message of the form "<file>:<line>: <reason>".

#include <cerrno>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <istream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

#include "imp/types.hpp"

namespace imp {

class SceneError : public std::runtime_error {
 public:
  using std::runtime_error::runtime_error;
};

namespace scene_detail {

// Splits one line into whitespace-separated tokens, dropping comments and a
// trailing '\r' (files edited on Windows).
inline std::vector<std::string> tokenize(std::string line) {
  if (!line.empty() && line.back() == '\r') line.pop_back();
  if (auto hash = line.find('#'); hash != std::string::npos) line.erase(hash);
  std::istringstream ss(line);
  std::vector<std::string> tokens;
  for (std::string t; ss >> t;) tokens.push_back(t);
  return tokens;
}

[[noreturn]] inline void fail(const std::string& source, int line, const std::string& msg) {
  throw SceneError(source + ":" + std::to_string(line) + ": " + msg);
}

[[noreturn]] inline void fail(const std::string& source, const std::string& msg) {
  throw SceneError(source + ": " + msg);
}

inline double parseDouble(const std::string& tok, const std::string& source, int line) {
  const char* begin = tok.c_str();
  char* end = nullptr;
  errno = 0;
  const double v = std::strtod(begin, &end);
  if (end == begin || *end != '\0') fail(source, line, "expected a number, got '" + tok + "'");
  if (errno == ERANGE || !std::isfinite(v)) fail(source, line, "number out of range: '" + tok + "'");
  return v;
}

inline int parseDim(const std::vector<std::string>& tokens, const std::string& source, int line) {
  if (tokens.size() != 2) {
    fail(source, line, "'dim' expects 1 value, got " + std::to_string(tokens.size() - 1));
  }
  const char* begin = tokens[1].c_str();
  char* end = nullptr;
  errno = 0;
  const long v = std::strtol(begin, &end, 10);
  if (end == begin || *end != '\0' || errno == ERANGE || v < 1 || v > 64) {
    fail(source, line, "'dim' must be a positive integer, got '" + tokens[1] + "'");
  }
  return static_cast<int>(v);
}

// Parses tokens[1..] as exactly n numbers.
inline std::vector<double> parseNumbers(const std::vector<std::string>& tokens, std::size_t n,
                                        const std::string& source, int line) {
  const std::size_t got = tokens.size() - 1;
  if (got != n) {
    fail(source, line,
         "'" + tokens[0] + "' expects " + std::to_string(n) + " values, got " + std::to_string(got));
  }
  std::vector<double> v;
  v.reserve(n);
  for (std::size_t i = 1; i < tokens.size(); ++i) v.push_back(parseDouble(tokens[i], source, line));
  return v;
}

}  // namespace scene_detail

template <int D>
struct Scene {
  static_assert(D >= 1, "Scene dimension must be positive");

  std::string id;            // file stem, e.g. "c1_a" for scenes/test/c1_a.scene
  Box<D> bounds;             // domain X = [bounds.lo, bounds.hi]
  State<D> start;
  State<D> goal;             // a single goal state (not a region)
  std::vector<Box<D>> boxes; // AABB obstacles

  // Reads a .scene file. Throws SceneError on I/O or format errors.
  static Scene load(const std::string& path) {
    std::ifstream in(path);
    if (!in) throw SceneError("cannot open scene file '" + path + "'");
    Scene s = parse(in, path);
    s.id = std::filesystem::path(path).stem().string();
    return s;
  }

  // Parses .scene text from a stream; `source` is used in error messages.
  static Scene parse(std::istream& in, const std::string& source = "<scene>") {
    using namespace scene_detail;

    Scene s;
    bool haveDim = false;
    int boundsLine = 0, startLine = 0, goalLine = 0;

    auto toState = [](const std::vector<double>& v, std::size_t offset) {
      State<D> q;
      for (int i = 0; i < D; ++i) q[i] = v[offset + i];
      return q;
    };
    auto readBox = [&](const std::vector<std::string>& tokens, int line) {
      const auto v = parseNumbers(tokens, 2 * D, source, line);
      Box<D> b{toState(v, 0), toState(v, D)};
      for (int i = 0; i < D; ++i) {
        if (!(b.lo[i] < b.hi[i])) {
          fail(source, line, "'" + tokens[0] + "' needs lo < hi on every axis (axis " +
                                 std::to_string(i) + ")");
        }
      }
      return b;
    };
    auto readState = [&](const std::vector<std::string>& tokens, int line, int& seenAt) {
      if (seenAt) {
        fail(source, line, "duplicate '" + tokens[0] + "' (first at line " +
                               std::to_string(seenAt) + ")");
      }
      seenAt = line;
      return toState(parseNumbers(tokens, D, source, line), 0);
    };

    std::string raw;
    for (int line = 1; std::getline(in, raw); ++line) {
      const auto tokens = tokenize(raw);
      if (tokens.empty()) continue;
      const std::string& cmd = tokens[0];

      if (cmd == "dim") {
        if (haveDim) fail(source, line, "duplicate 'dim'");
        const int dim = parseDim(tokens, source, line);
        if (dim != D) {
          fail(source, line, "scene has dim " + std::to_string(dim) + " but Scene<" +
                                 std::to_string(D) + "> was requested");
        }
        haveDim = true;
        continue;
      }
      if (!haveDim) fail(source, line, "'dim' must be the first command, got '" + cmd + "'");

      if (cmd == "bounds") {
        if (boundsLine) {
          fail(source, line, "duplicate 'bounds' (first at line " + std::to_string(boundsLine) + ")");
        }
        boundsLine = line;
        s.bounds = readBox(tokens, line);
      } else if (cmd == "start") {
        s.start = readState(tokens, line, startLine);
      } else if (cmd == "goal") {
        s.goal = readState(tokens, line, goalLine);
      } else if (cmd == "box") {
        s.boxes.push_back(readBox(tokens, line));
      } else {
        fail(source, line, "unknown command '" + cmd + "'");
      }
    }
    if (in.bad()) fail(source, "read error");

    if (!haveDim) fail(source, "missing 'dim'");
    if (!boundsLine) fail(source, "missing 'bounds'");
    if (!startLine) fail(source, "missing 'start'");
    if (!goalLine) fail(source, "missing 'goal'");

    auto inBounds = [&](const State<D>& q) {
      return (q.array() >= s.bounds.lo.array()).all() && (q.array() <= s.bounds.hi.array()).all();
    };
    if (!inBounds(s.start)) fail(source, startLine, "'start' is outside 'bounds'");
    if (!inBounds(s.goal)) fail(source, goalLine, "'goal' is outside 'bounds'");
    // Start/goal inside an obstacle is checked by the caller with CollisionChecker.

    return s;
  }
};

// Reads only the `dim` line, so imp_bench can dispatch to run<2>/<3>/<4>.
inline int readSceneDim(const std::string& path) {
  using namespace scene_detail;
  std::ifstream in(path);
  if (!in) throw SceneError("cannot open scene file '" + path + "'");
  std::string raw;
  for (int line = 1; std::getline(in, raw); ++line) {
    const auto tokens = tokenize(raw);
    if (tokens.empty()) continue;
    if (tokens[0] != "dim") fail(path, line, "'dim' must be the first command, got '" + tokens[0] + "'");
    return parseDim(tokens, path, line);
  }
  fail(path, "missing 'dim'");
}

}  // namespace imp
