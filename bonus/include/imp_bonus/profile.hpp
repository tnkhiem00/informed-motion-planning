#pragma once

#include <chrono>
#include <cstddef>
#include <cstdint>
#include <limits>

namespace imp_bonus::profile {
// Capture the initial path only for a dedicated validation run
template <typename Path>
inline thread_local void (*captureFirstPath)(const Path&) = nullptr;

struct Counters {
  std::uint64_t calls = 0;
  std::uint64_t nanoseconds = 0;
  bool has_first_solution = false;
  std::uint64_t first_solution_nanoseconds = 0;
  std::uint64_t first_solution_calls = 0;
  std::uint64_t first_solution_cc_nanoseconds = 0;
  std::size_t first_solution_iterations = 0;
  float first_solution_cost = std::numeric_limits<float>::infinity();
};
inline thread_local Counters counters;
inline void reset() { counters = {}; }
inline void firstSolution(float cost, std::uint64_t nanoseconds, std::size_t iterations) {
  if (!counters.has_first_solution) {
    counters.has_first_solution = true;
    counters.first_solution_cost = cost;
    counters.first_solution_nanoseconds = nanoseconds;
    counters.first_solution_iterations = iterations;
    counters.first_solution_calls = counters.calls;
    counters.first_solution_cc_nanoseconds = counters.nanoseconds;
  }
}

template <typename Robot, std::size_t rake, typename Environment, typename Block>
bool fkcc(const Environment& environment, const Block& block, bool attachment = false) {
#if defined(VAMP_CC_PROFILE) && VAMP_CC_PROFILE
  const auto before = std::chrono::steady_clock::now();
#endif
  const bool valid = attachment ? Robot::template fkcc_attach<rake>(environment, block)
                                : Robot::template fkcc<rake>(environment, block);
#if defined(VAMP_CC_PROFILE) && VAMP_CC_PROFILE
  ++counters.calls;
  counters.nanoseconds += static_cast<std::uint64_t>(
      std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - before).count());
#endif
  return valid;
}
}  // namespace imp_bonus::profile
