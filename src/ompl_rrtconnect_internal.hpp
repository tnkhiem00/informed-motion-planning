#pragma once

#include <ompl/geometric/planners/rrt/RRTConnect.h>

#include "imp/bench.hpp"

namespace imp::bench::detail {

class BenchmarkRRTConnect final : public ompl::geometric::RRTConnect {
 public:
  explicit BenchmarkRRTConnect(const ompl::base::SpaceInformationPtr& si)
      : RRTConnect(si, false) {}

  std::uint64_t storedNodeCount() const;

  template <int D>
  void execute(PlannerContext<D>& ctx);
};

}  // namespace imp::bench::detail
