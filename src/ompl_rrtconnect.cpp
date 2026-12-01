#include "imp/ompl_rrtconnect.hpp"

#include <ompl/base/goals/GoalState.h>
#include <ompl/geometric/PathGeometric.h>
#include <ompl/util/RandomNumbers.h>

#include "imp/path_metrics.hpp"
#include "ompl_adapters.hpp"
#include "ompl_rrtconnect_internal.hpp"

namespace imp::bench {
namespace ob = ompl::base;
namespace og = ompl::geometric;

namespace {
class TimedGoalState final : public ob::GoalState {
 public:
  TimedGoalState(const ob::SpaceInformationPtr& si, const RunControl& control)
      : GoalState(si), control_(control) {}

  bool isStartGoalPairValid(const ob::State* start, const ob::State* goal) const override {
    const bool valid = GoalState::isStartGoalPairValid(start, goal);
    // RRTConnect 1.5.2 checks the root pair after REACHED and before assembling the path
    if (valid && !first_) first_ = control_.elapsedMs();
    return valid;
  }

  std::optional<double> firstSolutionMs() const { return first_; }

 private:
  const RunControl& control_;
  mutable std::optional<double> first_;
};
}  // namespace

std::uint64_t detail::BenchmarkRRTConnect::storedNodeCount() const {
  return (tStart_ ? tStart_->size() : 0) + (tGoal_ ? tGoal_->size() : 0);
}

template <int D>
void detail::BenchmarkRRTConnect::execute(PlannerContext<D>& ctx) {
  auto problem = std::make_shared<ob::ProblemDefinition>(si_);
  ob::ScopedState<> start(si_), goal_state(si_);
  ompl_adapters::toOmpl(ctx.scene.start, start.get());
  ompl_adapters::toOmpl(ctx.scene.goal, goal_state.get());
  problem->addStartState(start);
  auto goal = std::make_shared<TimedGoalState>(si_, ctx.control);
  goal->setState(goal_state);
  problem->setGoal(goal);
  setProblemDefinition(problem);
  setRange(ctx.options.eta);
  setup();
  // SelfConfig auto-selects a range below machine epsilon during setup
  if (getRange() != ctx.options.eta) setRange(ctx.options.eta);

  const ob::PlannerTerminationCondition deadline([&] { return ctx.control.beforeValidation().has_value(); });
  const auto status = solve(deadline);
  const bool exact = status == ob::PlannerStatus::EXACT_SOLUTION;
  if (exact != problem->hasExactSolution() || exact != goal->firstSolutionMs().has_value())
    throw std::logic_error("RRTConnect exact status, path and connection timestamp disagree");
  if (!exact) {
    if (status != ob::PlannerStatus::TIMEOUT && status != ob::PlannerStatus::APPROXIMATE_SOLUTION)
      throw std::runtime_error("RRTConnect failed: " + status.asString());
    if (ctx.control.beforeValidation() != StopReason::time_limit)
      throw std::runtime_error("RRTConnect stopped before the time limit without an exact solution");
  }

  const auto measure_progress = [&] { return Progress{std::nullopt, storedNodeCount()}; };
  const auto measure_best = [&]() -> std::optional<PathQuality> {
    if (!exact) return std::nullopt;
    const auto path = std::dynamic_pointer_cast<og::PathGeometric>(problem->getSolutionPath());
    if (!path || path->getStateCount() == 0) throw std::logic_error("Missing exact geometric path");
    std::vector<State<D>> points;
    points.reserve(path->getStateCount());
    for (const auto* state : path->getStates()) points.push_back(ompl_adapters::fromOmpl<D>(state));
    const auto metrics = pathMetrics<D>(points, [&](const State<D>& q) { return ctx.checker.clearance(q); },
                                        ctx.options.clearance_step);
    return PathQuality{metrics.length, metrics.clearance, metrics.smoothness};
  };
  ctx.control.finishMeasured(exact ? StopReason::planner_finished : StopReason::time_limit,
                             measure_progress, measure_best, goal->firstSolutionMs());
}

template void detail::BenchmarkRRTConnect::execute<2>(PlannerContext<2>&);
template void detail::BenchmarkRRTConnect::execute<3>(PlannerContext<3>&);
template void detail::BenchmarkRRTConnect::execute<4>(PlannerContext<4>&);

template <int D>
void executeOmplRRTConnect(PlannerContext<D>& ctx) {
  ompl::RNG::setSeed(effectiveOmplSeed(ctx.seed));
  auto si = ompl_adapters::makeSpaceInformation(ctx.scene, ctx.checker);
  detail::BenchmarkRRTConnect planner(si);
  planner.execute(ctx);
}

template void executeOmplRRTConnect<2>(PlannerContext<2>&);
template void executeOmplRRTConnect<3>(PlannerContext<3>&);
template void executeOmplRRTConnect<4>(PlannerContext<4>&);

}  // namespace imp::bench
