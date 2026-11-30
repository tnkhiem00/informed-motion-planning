#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>
#include <limits>
#include <stdexcept>
#include <vector>

#include "imp/types.hpp"

namespace imp {

template <int D>
struct PathMetrics {
  double length = 0.0;
  double clearance = kInf;
  double smoothness = 0.0;
};

template <int D, class Clearance>
PathMetrics<D> pathMetrics(const std::vector<State<D>>& path,
                           Clearance clearance_at,
                           double clearance_step) {
  if (!std::isfinite(clearance_step) || !(clearance_step > 0.0))
    throw std::invalid_argument("clearance_step must be positive");
  PathMetrics<D> m;
  if (path.empty()) return m;
  for (const auto& q : path) m.clearance = std::min(m.clearance, clearance_at(q));
  for (std::size_t i = 1; i < path.size(); ++i) {
    const double len = distance<D>(path[i - 1], path[i]);
    m.length += len;
    const double required_steps = std::ceil(len / clearance_step);
    constexpr std::size_t kMaxSamplesPerSegment = 10'000'000;
    if (!std::isfinite(required_steps) ||
        required_steps > static_cast<double>(kMaxSamplesPerSegment))
      throw std::invalid_argument("clearance_step requires too many samples for a path segment");
    const auto steps = std::max<std::size_t>(1, static_cast<std::size_t>(required_steps));
    for (std::size_t j = 1; j < steps; ++j) {
      const double t = static_cast<double>(j) / static_cast<double>(steps);
      m.clearance = std::min(m.clearance, clearance_at(path[i - 1] + t * (path[i] - path[i - 1])));
    }
  }
  for (std::size_t i = 1; i + 1 < path.size(); ++i) {
    const auto a = path[i] - path[i - 1];
    const auto b = path[i + 1] - path[i];
    const double denom = a.norm() * b.norm();
    if (denom <= 1e-12) continue;
    const double angle = std::acos(std::clamp(a.dot(b) / denom, -1.0, 1.0));
    m.smoothness += angle * angle;
  }
  return m;
}

}  // namespace imp
