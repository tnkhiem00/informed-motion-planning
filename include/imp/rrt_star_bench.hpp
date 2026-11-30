#pragma once

#include <limits>
#include "imp/rrt_star.hpp"
#include "imp/sampler.hpp"

namespace imp::bench {
template <int D>
void executeRRTStar(PlannerContext<D>& ctx) {
  using Planner = RRTStar<D>;
  typename Planner::Options options;
  options.informed = ctx.options.planner == PlannerId::informed_rrt_star;
  options.rewire = ctx.options.rewire;
  options.eta = ctx.options.eta;
  options.gamma_factor = ctx.options.gamma_factor;
  options.goal_bias = ctx.options.goal_bias;
  options.max_time_ms = 0.0;
  options.max_iterations = std::numeric_limits<long>::max();
  options.max_collision_checks = 0;
  options.log_interval_ms = ctx.options.log_interval_ms;
  HyperellipsoidSampler<D> sampler(ctx.scene.bounds, ctx.scene.start, ctx.scene.goal, 0.0);
  Planner planner(ctx.scene.bounds, ctx.scene.start, ctx.scene.goal,
      [&sampler](double, std::mt19937_64& rng) { return sampler.sample(rng); },
      [&ctx](const State<D>& q) { return ctx.checker.isValid(q); },
      [&ctx](const State<D>& a, const State<D>& b) {
        return ctx.checker.isMotionValid(a, b);
      }, options,
      [&sampler](double cost) { sampler.setCost(cost); },
      [&ctx](const State<D>& q) { return ctx.checker.clearance(q); });
  planner.solve(ctx.seed, {}, &ctx);
}
}  // namespace imp::bench
