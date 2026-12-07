#pragma once

#include <chrono>
#include <cstdint>
#include <limits>

namespace imp_bonus::profile {
struct Counters {
  std::uint64_t calls = 0;
  std::uint64_t nanoseconds = 0;
  std::uint64_t first_solution_nanoseconds = 0;
  float first_solution_cost = std::numeric_limits<float>::infinity();
};
inline thread_local Counters counters;
inline void reset() { counters = {}; }
inline void firstSolution(float cost, std::uint64_t nanoseconds) {
  if (counters.first_solution_nanoseconds == 0) {
    counters.first_solution_cost = cost;
    counters.first_solution_nanoseconds = nanoseconds;
  }
}

template <typename Robot, std::size_t rake, typename Environment, typename Block>
bool fkcc(const Environment& environment, const Block& block, bool attachment = false) {
#ifdef VAMP_CC_PROFILE
  const auto before = std::chrono::steady_clock::now();
#endif
  const bool valid = attachment ? Robot::template fkcc_attach<rake>(environment, block)
                                : Robot::template fkcc<rake>(environment, block);
#ifdef VAMP_CC_PROFILE
  ++counters.calls;
  counters.nanoseconds += static_cast<std::uint64_t>(
      std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now() - before).count());
#endif
  return valid;
}
}  // namespace imp_bonus::profile
