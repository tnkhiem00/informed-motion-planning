#pragma once

#include <cmath>
#include <cstdint>
#include <iomanip>
#include <ios>
#include <limits>
#include <locale>
#include <map>
#include <optional>
#include <ostream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <string_view>

#include "imp/bench.hpp"

namespace imp::bench {

struct CsvRow {
  PlannerId planner;
  std::string scene_id;
  int dim;
  std::uint32_t seed;
  std::uint64_t run_id;
  std::optional<std::uint64_t> iter;
  double elapsed_ms;
  std::optional<PathQuality> best;
  std::optional<std::uint64_t> collision_checks;
  std::optional<std::uint64_t> nodes_expanded;
  std::optional<std::uint64_t> peak_memory_kb;
};

namespace detail {

inline void validateMeasurements(double elapsed, const std::optional<PathQuality>& best) {
  const auto valid = [](double x) { return std::isfinite(x) && x >= 0; };
  if (!valid(elapsed) ||
      (best && (!valid(best->length) || !valid(best->clearance) || !valid(best->smoothness))))
    throw std::invalid_argument("Benchmark measurements must be finite and non-negative");
}

inline const char* plannerName(PlannerId id) {
  switch (id) {
    case PlannerId::rrt_star: return "rrt_star";
    case PlannerId::informed_rrt_star: return "informed_rrt_star";
    case PlannerId::ompl_rrtconnect: return "ompl_rrtconnect";
  }
  throw std::invalid_argument("Unknown benchmark planner ID");
}

inline std::string csvField(const std::string& value) {
  if (value.find_first_of(",\"\r\n") == std::string::npos) return value;
  std::string quoted = "\"";
  for (char c : value) {
    if (c == '"') quoted += '"';
    quoted += c;
  }
  return quoted + '"';
}

inline void writeText(std::ostream& out, std::string_view text) {
  out.write(text.data(), static_cast<std::streamsize>(text.size()));
  if (!out) throw std::ios_base::failure("Failed to write benchmark record");
}

inline void writeCount(std::ostream& out, const std::optional<std::uint64_t>& count) {
  if (count) out << *count;
}

}  // namespace detail

class CsvLogger {
 public:
  explicit CsvLogger(std::ostream& out) : out_(out) {
    detail::writeText(out_, "planner,scene_id,dim,seed,run_id,iter,elapsed_ms,best_cost,"
                            "clearance,smoothness,collision_checks,nodes_expanded,peak_memory_kb\n");
  }

  void write(const CsvRow& row) {
    detail::validateMeasurements(row.elapsed_ms, row.best);

    // Isolate wire formatting from the caller's locale, flags and precision
    std::ostringstream line;
    line.exceptions(std::ios::failbit | std::ios::badbit);
    line.imbue(std::locale::classic());
    line << std::setprecision(std::numeric_limits<double>::max_digits10)
         << detail::plannerName(row.planner) << ',' << detail::csvField(row.scene_id) << ','
         << row.dim << ',' << row.seed << ',' << row.run_id << ',';
    detail::writeCount(line, row.iter);
    line << ',' << row.elapsed_ms << ',';
    if (row.best) {
      line << row.best->length << ',' << row.best->clearance << ',' << row.best->smoothness;
    } else {
      line << "inf,,";
    }
    line << ',';
    detail::writeCount(line, row.collision_checks);
    line << ',';
    detail::writeCount(line, row.nodes_expanded);
    line << ',';
    detail::writeCount(line, row.peak_memory_kb);
    line << '\n';
    detail::writeText(out_, line.str());
  }

 private:
  std::ostream& out_;
};

using Metadata = std::map<std::string, std::string>;

inline void writeMetadata(std::ostream& out, const Metadata& values) {
  std::string text;
  for (const auto& [key, value] : values) {
    if (key.empty() || key.find_first_of("=\r\n") != std::string::npos) {
      throw std::invalid_argument("Invalid benchmark metadata key");
    }
    if (value.find_first_of("\r\n") != std::string::npos) {
      throw std::invalid_argument("Line break in benchmark metadata value for " + key);
    }
    text += key + '=' + value + '\n';
  }
  detail::writeText(out, text);
}

}  // namespace imp::bench
