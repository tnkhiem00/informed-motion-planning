#pragma once

#include "imp/bench.hpp"

namespace imp::bench {

constexpr std::uint32_t effectiveOmplSeed(std::uint32_t seed) {
  return seed == 0 ? 1'000'003u : seed;
}

template <int D>
void executeOmplRRTConnect(PlannerContext<D>& ctx);

}  // namespace imp::bench
