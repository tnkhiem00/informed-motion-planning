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
  }

  Result solve(std::uint64_t seed, Progress progress = {}) const {
    if (!is_valid_(start_) || !is_valid_(goal_))
      throw std::invalid_argument("RRTStar start and goal must be valid");
    Result result;
    Tree<D> tree(start_);
    KdTree<D> index;
    index.insert(start_, 0);
    std::vector<int> goal_candidates;
    std::mt19937_64 rng(seed);
    std::uniform_real_distribution<double> unit(0.0, 1.0);
    const double volume = boxVolume(bounds_);
    const double gamma = options_.gamma_factor *
        std::pow(2.0 * (1.0 + 1.0 / D) * volume / unitBallVolume(), 1.0 / D);
    using Clock = std::chrono::steady_clock;
    auto wall_start = Clock::now();
    double paused_ms = 0.0;
    auto elapsed = [&] {
      return std::chrono::duration<double, std::milli>(Clock::now() - wall_start).count() - paused_ms;
    };
    auto check_motion = [&](const State<D>& a, const State<D>& b) {
      if (limitReached(result, elapsed())) return false;
      ++result.collision_checks;
      return is_motion_valid_(a, b);
    };
    double next_log = options_.log_interval_ms;
    while (!limitReached(result, elapsed())) {
      State<D> sample = unit(rng) < options_.goal_bias ? goal_ : sampler_(
          options_.informed ? result.best_cost : kInf, rng);
      const int nearest_id = index.nearest(sample);
      if (nearest_id < 0) break;
      const auto delta = sample - tree.state(nearest_id);
      const double length = delta.norm();
      if (length <= 1e-12) { ++result.iterations; continue; }
      State<D> q = sample;
      if (length > options_.eta) q = tree.state(nearest_id) + (options_.eta / length) * delta;
      if (!insideBounds(q)) { ++result.iterations; continue; }
      if (!check_motion(tree.state(nearest_id), q)) { ++result.iterations; continue; }

      const int n = tree.size() + 1;
      const double radius = std::min(gamma * std::pow(std::log(static_cast<double>(std::max(2, n))) / n, 1.0 / D), options_.eta);
      std::vector<int> near;
      index.near(q, radius, near);
      if (std::find(near.begin(), near.end(), nearest_id) == near.end()) near.push_back(nearest_id);
      int parent = -1;
      double parent_cost = kInf;
      for (int candidate : near) {
        if (limitReached(result, elapsed())) break;
        const double cost = tree.cost(candidate) + distance<D>(tree.state(candidate), q);
        if (cost < parent_cost) {
          if (check_motion(tree.state(candidate), q)) {
            parent = candidate;
            parent_cost = cost;
          }
        }
      }
      if (limitReached(result, elapsed())) { ++result.iterations; break; }
      if (parent < 0) { ++result.iterations; continue; }
      const int id = tree.add(q, parent);
      index.insert(q, id);
      if (options_.rewire) {
        for (int candidate : near) {
          if (limitReached(result, elapsed())) break;
          if (candidate == parent || candidate == 0) continue;
          const double cost = tree.cost(id) + distance<D>(tree.state(candidate), q);
          if (cost + 1e-12 < tree.cost(candidate)) {
            if (check_motion(q, tree.state(candidate))) tree.changeParent(candidate, id, cost);
          }
        }
      }
      if (distance<D>(q, goal_) <= options_.eta && check_motion(q, goal_)) {
        if (std::find(goal_candidates.begin(), goal_candidates.end(), id) == goal_candidates.end()) goal_candidates.push_back(id);
      }
      const double old_best = result.best_cost;
      updateBest(tree, goal_candidates, result);
      if (options_.informed && result.best_cost < old_best && informed_update_) informed_update_(result.best_cost);
      ++result.iterations;
      if (progress && options_.log_interval_ms > 0.0 && elapsed() >= next_log) {
        const auto pause_start = Clock::now();
        result.elapsed_ms = elapsed();
        result.nodes_expanded = tree.size();
        updateMetrics(result);
        progress(result);
        paused_ms += std::chrono::duration<double, std::milli>(Clock::now() - pause_start).count();
        next_log = elapsed() + options_.log_interval_ms;
      }
    }
    result.elapsed_ms = elapsed();
    result.nodes_expanded = tree.size();
    updateMetrics(result);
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
  void updateBest(const Tree<D>& tree, const std::vector<int>& candidates, Result& r) const {
    for (int id : candidates) {
      const double cost = tree.cost(id) + distance<D>(tree.state(id), goal_);
      if (cost < r.best_cost) {
        r.best_cost = cost;
        r.solved = true;
        r.path = tree.pathToRoot(id);
        std::reverse(r.path.begin(), r.path.end());
        r.path.push_back(goal_);
      }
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
