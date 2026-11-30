#pragma once

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <functional>
#include <limits>
#include <random>
#include <stdexcept>
#include <utility>
#include <vector>

#include "imp/kdtree.hpp"
#include "imp/bench.hpp"
#include "imp/path_metrics.hpp"
#include "imp/tree.hpp"

namespace imp {

template <int D>
class RRTStar {
 public:
  struct Options {
    bool informed = false;
    bool rewire = true;
    double eta = 1.0;
    double gamma_factor = 1.1;
    double goal_bias = 0.05;
    double max_time_ms = 1000.0;
    long max_iterations = 0;
    long max_collision_checks = 0;
    double log_interval_ms = 100.0;
  };

  struct Result {
    bool solved = false;
    double best_cost = kInf;
    std::vector<State<D>> path;
    long iterations = 0;
    int nodes_expanded = 0;
    std::uint64_t collision_checks = 0;
    double elapsed_ms = 0.0;
    double clearance = kInf;
    double smoothness = 0.0;
  };

  using Sampler = std::function<State<D>(double, std::mt19937_64&)>;
  using ValidState = std::function<bool(const State<D>&)>;
  using ValidMotion = std::function<bool(const State<D>&, const State<D>&)>;
  using Progress = std::function<void(const Result&)>;
  using InformedCostUpdate = std::function<void(double)>;
  using ClearanceAt = std::function<double(const State<D>&)>;

  RRTStar(const Box<D>& bounds, const State<D>& start, const State<D>& goal,
          Sampler sampler, ValidState is_valid, ValidMotion is_motion_valid,
          Options options = {}, InformedCostUpdate informed_update = {},
          ClearanceAt clearance_at = {})
      : bounds_(bounds), start_(start), goal_(goal), sampler_(std::move(sampler)),
        is_valid_(std::move(is_valid)), is_motion_valid_(std::move(is_motion_valid)),
        options_(options), informed_update_(std::move(informed_update)),
        clearance_at_(std::move(clearance_at)) {
    if (!std::isfinite(options_.eta) || !(options_.eta > 0.0) ||
        !std::isfinite(options_.gamma_factor) || !(options_.gamma_factor > 0.0) ||
        !std::isfinite(options_.goal_bias) || options_.goal_bias < 0.0 || options_.goal_bias > 1.0 ||
        !std::isfinite(options_.max_time_ms) || options_.max_time_ms < 0.0 || options_.max_iterations < 0 ||
        options_.max_collision_checks < 0 || !std::isfinite(options_.log_interval_ms) ||
        options_.log_interval_ms < 0.0 ||
        (options_.max_time_ms == 0.0 && options_.max_iterations == 0 && options_.max_collision_checks == 0))
      throw std::invalid_argument("invalid RRTStar options");
    if (!sampler_ || !is_valid_ || !is_motion_valid_)
      throw std::invalid_argument("RRTStar callbacks must be provided");
    if (!(bounds_.lo.array().isFinite().all()) || !(bounds_.hi.array().isFinite().all()) ||
        !(bounds_.hi.array() > bounds_.lo.array()).all())
      throw std::invalid_argument("RRTStar bounds must be finite and have positive extents");
    const double volume = boxVolume(bounds_);
    if (!std::isfinite(volume) || !(volume > 0.0))
      throw std::invalid_argument("RRTStar bounds must have a finite positive volume");
  }

  Result solve(std::uint64_t seed, Progress progress = {},
               bench::PlannerContext<D>* context = nullptr) const {
    if (!context && (!is_valid_(start_) || !is_valid_(goal_)))
      throw std::invalid_argument("RRTStar start and goal must be valid");
    Result result;
    Tree<D> tree(start_);
    KdTree<D> index;
    index.insert(start_, 0);
    if (context && context->tree_events)
      context->tree_events->add(0, 0, -1, start_);
    std::vector<bool> goal_connected(1, false);
    std::mt19937_64 local_rng(seed);
    auto& rng = context ? context->rng : local_rng;
    std::uniform_real_distribution<double> unit(0.0, 1.0);
    const double volume = boxVolume(bounds_);
    const double gamma = options_.gamma_factor *
        std::pow(2.0 * (1.0 + 1.0 / D) * volume / unitBallVolume(), 1.0 / D);
    using Clock = std::chrono::steady_clock;
    auto wall_start = Clock::now();
    double paused_ms = 0.0;
    auto elapsed = [&] {
      if (context) return context->control.elapsedMs();
      return std::chrono::duration<double, std::milli>(Clock::now() - wall_start).count() - paused_ms;
    };
    auto stopped = [&] {
      return context ? context->control.beforeIteration(result.iterations).has_value()
                     : limitReached(result, elapsed());
    };
    auto validation_stopped = [&] {
      return context ? context->control.beforeValidation().has_value()
                     : limitReached(result, elapsed());
    };
    auto check_motion = [&](const State<D>& a, const State<D>& b) {
      if (validation_stopped()) return false;
      ++result.collision_checks;
      return is_motion_valid_(a, b);
    };
    double next_log = options_.log_interval_ms;
    std::optional<double> first_solution_ms;
    auto measure = [&]() -> std::optional<bench::PathQuality> {
      if (!result.solved) return std::nullopt;
      const auto m = pathMetrics<D>(result.path,
          [&](const State<D>& q) { return clearance_at_ ? clearance_at_(q) : kInf; },
          context ? context->options.clearance_step : options_.eta / 10.0);
      return bench::PathQuality{m.length, m.clearance, m.smoothness};
    };
    auto finish_iteration = [&] {
      ++result.iterations;
      if (context && context->control.logDue())
        context->control.report({static_cast<std::uint64_t>(result.iterations),
                                 static_cast<std::uint64_t>(tree.size())}, measure);
      if (!context && progress && options_.log_interval_ms > 0.0 && elapsed() >= next_log) {
        const auto pause_start = Clock::now();
        result.elapsed_ms = elapsed();
        result.nodes_expanded = tree.size();
        updateMetrics(result);
        progress(result);
        paused_ms += std::chrono::duration<double, std::milli>(Clock::now() - pause_start).count();
        next_log = elapsed() + options_.log_interval_ms;
      }
    };
    std::vector<int> near;
    std::vector<int> descendant_stack;
    if ((start_.array() == goal_.array()).all()) {
      result.solved = true;
      result.best_cost = 0.0;
      result.path = {start_};
      if (options_.informed && informed_update_) informed_update_(0.0);
      result.nodes_expanded = tree.size();
      if (context && context->tree_events)
        context->tree_events->best(0, 0.0);
      if (context) {
        first_solution_ms = elapsed();
        context->control.finish(bench::StopReason::planner_finished, {0, 1},
                                measure, first_solution_ms);
      } else {
        result.elapsed_ms = elapsed();
        updateMetrics(result);
      }
      return result;
    }
    while (!stopped()) {
      State<D> sample = unit(rng) < options_.goal_bias ? goal_ : sampler_(
          options_.informed ? result.best_cost : kInf, rng);
      const int nearest_id = index.nearest(sample);
      if (nearest_id < 0) break;
      const auto delta = sample - tree.state(nearest_id);
      const double length = delta.norm();
      if (length == 0.0) { finish_iteration(); continue; }
      State<D> q = sample;
      if (length > options_.eta) q = tree.state(nearest_id) + (options_.eta / length) * delta;
      if (!insideBounds(q)) { finish_iteration(); continue; }
      if (!check_motion(tree.state(nearest_id), q)) { finish_iteration(); continue; }

      const int n = tree.size() + 1;
      const double radius = std::min(gamma * std::pow(std::log(static_cast<double>(std::max(2, n))) / n, 1.0 / D), options_.eta);
      near.clear();
      index.near(q, radius, near);
      if (std::find(near.begin(), near.end(), nearest_id) == near.end()) near.push_back(nearest_id);
      int parent = nearest_id;
      double parent_cost = tree.cost(nearest_id) + distance<D>(tree.state(nearest_id), q);
      bool parent_search_interrupted = false;
      for (int candidate : near) {
        if (candidate == nearest_id) continue;
        const double cost = tree.cost(candidate) + distance<D>(tree.state(candidate), q);
        if (cost >= parent_cost) continue;
        if (validation_stopped()) {
          parent_search_interrupted = true;
          break;
        }
        if (check_motion(tree.state(candidate), q)) {
          parent = candidate;
          parent_cost = cost;
        } else if (validation_stopped()) {
          parent_search_interrupted = true;
          break;
        }
      }
      if (parent_search_interrupted) break;
      const bool q_is_goal = (q.array() == goal_.array()).all();
      if (q_is_goal) {
        const double old_best = result.best_cost;
        updateBest(tree, parent, result);
        if (context && result.best_cost < old_best && context->tree_events)
          context->tree_events->best(result.iterations + 1, result.best_cost);
        if (context && result.solved && !first_solution_ms)
          first_solution_ms = elapsed();
        if (options_.informed && result.best_cost < old_best && informed_update_)
          informed_update_(result.best_cost);
        finish_iteration();
        continue;
      }
      const int id = tree.add(q, parent);
      index.insert(q, id);
      goal_connected.push_back(false);
      if (context && context->tree_events)
        context->tree_events->add(result.iterations + 1, id, parent, q);
      const double old_best = result.best_cost;
      if (options_.rewire) {
        for (int candidate : near) {
          if (validation_stopped()) break;
          if (candidate == parent || candidate == 0) continue;
          const double cost = tree.cost(id) + distance<D>(tree.state(candidate), q);
          if (cost + 1e-12 < tree.cost(candidate)) {
            if (check_motion(q, tree.state(candidate))) {
              tree.changeParent(candidate, id, cost);
              descendant_stack.clear();
              descendant_stack.push_back(candidate);
              while (!descendant_stack.empty()) {
                const int changed = descendant_stack.back();
                descendant_stack.pop_back();
                if (goal_connected[changed]) updateBest(tree, changed, result);
                const auto& children = tree.children(changed);
                descendant_stack.insert(descendant_stack.end(), children.begin(), children.end());
              }
              if (context && context->tree_events)
                context->tree_events->rewire(result.iterations + 1, candidate, id);
            }
          }
        }
      }
      if (distance<D>(q, goal_) <= options_.eta && check_motion(q, goal_))
        goal_connected[id] = true;
      if (goal_connected[id]) updateBest(tree, id, result);
      if (context && result.best_cost < old_best && context->tree_events)
        context->tree_events->best(result.iterations + 1, result.best_cost);
      if (context && result.solved && !first_solution_ms)
        first_solution_ms = elapsed();
      if (options_.informed && result.best_cost < old_best && informed_update_) informed_update_(result.best_cost);
      finish_iteration();
    }
    result.elapsed_ms = elapsed();
    result.nodes_expanded = tree.size();
    if (!context) updateMetrics(result);
    if (context) {
      const auto reason = context->control.beforeIteration(result.iterations)
          .value_or(bench::StopReason::planner_finished);
      context->control.finish(reason,
          {static_cast<std::uint64_t>(result.iterations),
           static_cast<std::uint64_t>(tree.size())}, measure, first_solution_ms);
    }
    return result;
  }

 private:
  static double boxVolume(const Box<D>& b) {
    double v = 1.0;
    for (int i = 0; i < D; ++i) v *= b.hi[i] - b.lo[i];
    return v;
  }
  static double unitBallVolume() {
    return std::pow(std::acos(-1.0), D / 2.0) / std::tgamma(D / 2.0 + 1.0);
  }
  bool insideBounds(const State<D>& q) const {
    return (q.array() >= bounds_.lo.array()).all() && (q.array() <= bounds_.hi.array()).all();
  }
  bool limitReached(const Result& r, double ms) const {
    return (options_.max_time_ms > 0 && ms >= options_.max_time_ms) ||
           (options_.max_iterations > 0 && r.iterations >= options_.max_iterations) ||
           (options_.max_collision_checks > 0 && r.collision_checks >= static_cast<std::uint64_t>(options_.max_collision_checks));
  }
  void updateBest(const Tree<D>& tree, int id, Result& r) const {
      const double cost = tree.cost(id) + distance<D>(tree.state(id), goal_);
      if (cost < r.best_cost) {
        r.best_cost = cost;
        r.solved = true;
        r.path = tree.pathToRoot(id);
        std::reverse(r.path.begin(), r.path.end());
        r.path.push_back(goal_);
      }
  }
  void updateMetrics(Result& r) const {
    if (!r.solved) return;
    const auto m = pathMetrics<D>(r.path,
        [&](const State<D>& q) { return clearance_at_ ? clearance_at_(q) : kInf; },
        options_.eta / 10.0);
    r.clearance = m.clearance;
    r.smoothness = m.smoothness;
  }
  Box<D> bounds_;
  State<D> start_, goal_;
  Sampler sampler_;
  ValidState is_valid_;
  ValidMotion is_motion_valid_;
  Options options_;
  InformedCostUpdate informed_update_;
  ClearanceAt clearance_at_;
};

}  // namespace imp
