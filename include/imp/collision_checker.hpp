#pragma once

// AABB collision checker for D-dimensional scenes
// Bounds and obstacles are closed boxes (touching an obstacle is a collision)

#include <algorithm>
#include <atomic>
#include <cmath>
#include <cstdint>
#include <limits>

#include <boost/multiprecision/cpp_int.hpp>

#include "imp/scene.hpp"

namespace imp {

template <int D>
class CollisionChecker {
 public:
  // Keeps a reference to scene, caller must keep it alive and unmodified
  explicit CollisionChecker(const Scene<D>& scene) : scene_(scene) {}
  CollisionChecker(const Scene<D>&&) = delete;

  bool isValid(const State<D>& q) const {
    state_checks_.fetch_add(1, std::memory_order_relaxed);
    if (!contains(scene_.bounds, q)) return false;
    for (const auto& box : scene_.boxes) {
      if (contains(box, q)) return false;
    }
    return true;
  }

  // Segment check using slab test, only increments motionChecks()
  bool isMotionValid(const State<D>& a, const State<D>& b) const {
    motion_checks_.fetch_add(1, std::memory_order_relaxed);
    if (!contains(scene_.bounds, a) || !contains(scene_.bounds, b)) return false;
    for (const auto& box : scene_.boxes) {
      if (intersects(box, a, b)) return false;
    }
    return true;
  }

  // Distance to nearest obstacle or workspace wall (0 if invalid), doesn't affect counters
  double clearance(const State<D>& q) const {
    if (!contains(scene_.bounds, q)) return 0.0;
    long double best = kInf;
    for (int i = 0; i < D; ++i) {
      const long double x = q[i];
      best = std::min({best, x - scene_.bounds.lo[i], scene_.bounds.hi[i] - x});
    }
    for (const auto& box : scene_.boxes) {
      if (best == 0) break;
      long double distance = 0;
      for (int i = 0; i < D; ++i) {
        const long double x = q[i];
        const long double gap = std::max({box.lo[i] - x, x - box.hi[i], 0.0L});
        distance = std::hypot(distance, gap);
      }
      best = std::min(best, distance);
    }
    return static_cast<double>(best);
  }

  std::uint64_t stateChecks() const noexcept {
    return state_checks_.load(std::memory_order_relaxed);
  }
  std::uint64_t motionChecks() const noexcept {
    return motion_checks_.load(std::memory_order_relaxed);
  }

  // Reset between runs when no queries are in progress
  void resetCounters() noexcept {
    state_checks_.store(0, std::memory_order_relaxed);
    motion_checks_.store(0, std::memory_order_relaxed);
  }

 private:
  static bool contains(const Box<D>& box, const State<D>& q) {
    return (q.array() >= box.lo.array()).all() && (q.array() <= box.hi.array()).all();
  }

  // Stores t = (plane - start) / (end - start) without dividing
  // Normalized so start < end (positive denominator) and plane is between them
  struct Crossing {
    double start;
    double plane;
    double end;
  };

  static Crossing crossing(double start, double end, double plane) {
    if (start < end) return {start, plane, end};
    return {-start, -plane, -end};
  }

  using Integer = boost::multiprecision::cpp_int;

  // Scale a double into an exact integer in units of the smallest subnormal
  // The shared scale factor cancels out when we cross-multiply
  static Integer coordinateUnits(double value) {
    using Format = std::numeric_limits<double>;
    static_assert(Format::radix == 2 && Format::digits <= 63);
    if (value == 0) return 0;
    int exponent;
    const double fraction = std::frexp(value, &exponent);
    const auto significand = static_cast<std::int64_t>(std::ldexp(fraction, Format::digits));
    const int shift = exponent - Format::min_exponent;
    if (shift < 0) return significand / (std::int64_t{1} << -shift);
    Integer units = significand;
    units <<= shift;
    return units;
  }

  // True if lhs < rhs without losing precision to floating-point division
  static bool earlier(const Crossing& lhs, const Crossing& rhs) {
    if (lhs.plane == lhs.start) return rhs.plane != rhs.start;
    if (rhs.plane == rhs.end) return lhs.plane != lhs.end;
    if (lhs.plane == lhs.end || rhs.plane == rhs.start) return false;

    // Try fast long double check first, fall back to exact cpp_int if too close or out of range
    using Precision = std::numeric_limits<long double>;
    if constexpr (Precision::is_iec559) {
      const long double lhs_num = static_cast<long double>(lhs.plane) - lhs.start;
      const long double lhs_den = static_cast<long double>(lhs.end) - lhs.start;
      const long double rhs_num = static_cast<long double>(rhs.plane) - rhs.start;
      const long double rhs_den = static_cast<long double>(rhs.end) - rhs.start;
      const long double left = lhs_num * rhs_den;
      const long double right = rhs_num * lhs_den;
      if (std::isnormal(left) && std::isnormal(right)) {
        const long double bound = std::max(
            Precision::min(), 8 * Precision::epsilon() * std::max(left, right));
        if (std::abs(left - right) > bound) return left < right;
      }
    }

    const Integer lhs_start = coordinateUnits(lhs.start);
    const Integer rhs_start = coordinateUnits(rhs.start);
    const Integer lhs_num = coordinateUnits(lhs.plane) - lhs_start;
    const Integer lhs_den = coordinateUnits(lhs.end) - lhs_start;
    const Integer rhs_num = coordinateUnits(rhs.plane) - rhs_start;
    const Integer rhs_den = coordinateUnits(rhs.end) - rhs_start;
    return lhs_num * rhs_den < rhs_num * lhs_den;
  }

  static bool intersects(const Box<D>& box, const State<D>& a, const State<D>& b) {
    Crossing enter{0, 0, 1};
    Crossing exit{0, 1, 1};
    for (int i = 0; i < D; ++i) {
      const double lo = box.lo[i], hi = box.hi[i];
      if (std::max(a[i], b[i]) < lo || std::min(a[i], b[i]) > hi) return false;
      // If a[i] == b[i] here, the segment is already inside [lo, hi] on this axis
      if (a[i] < lo || a[i] > hi) {
        const auto entry = crossing(a[i], b[i], a[i] < lo ? lo : hi);
        if (earlier(enter, entry)) enter = entry;
      }
      if (b[i] < lo || b[i] > hi) {
        const auto leave = crossing(a[i], b[i], b[i] < lo ? lo : hi);
        if (earlier(leave, exit)) exit = leave;
      }
      if (earlier(exit, enter)) return false;  // Touching at enter == exit still counts as hit
    }
    return true;
  }

  const Scene<D>& scene_;
  mutable std::atomic<std::uint64_t> state_checks_{0};
  mutable std::atomic<std::uint64_t> motion_checks_{0};
};

}  // namespace imp
