#pragma once

// Common types shared by every module (design Part I, §I.3–I.4).
// All modules are templated on the compile-time dimension D ∈ {2, 3, 4}.

#include <limits>

#include <Eigen/Core>

namespace imp {

// A configuration / point in R^D.
template <int D>
using State = Eigen::Matrix<double, D, 1>;

// Axis-aligned box [lo, hi] in R^D. Used both for the domain X and for
// obstacles. Obstacle boxes are treated as CLOSED sets (touching = collision);
// that rule lives in CollisionChecker, not here.
template <int D>
struct Box {
  State<D> lo;
  State<D> hi;
};

inline constexpr double kInf = std::numeric_limits<double>::infinity();

// Euclidean distance — the path cost metric.
template <int D>
inline double distance(const State<D>& a, const State<D>& b) {
  return (a - b).norm();
}

}  // namespace imp
