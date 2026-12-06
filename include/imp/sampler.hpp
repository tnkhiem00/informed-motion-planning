#pragma once

// Samplers for RRT* and Informed RRT* (design Part I §I.4.4, SRS FR-3).
//
//   UniformSampler<D>         uniform on X = [lo, hi]^D, with goal bias.
//   HyperellipsoidSampler<D>  uniform on X ∩ {x : ‖x − x_s‖ + ‖x_g − x‖ ≤ c_best}
//                             (Gammell et al., arXiv:1404.2334, Alg. 2), same goal bias.
//
// Use one HyperellipsoidSampler for both planners: until setCost() is called
// (c_best = ∞) it returns exactly the same sequence as UniformSampler, so RRT*
// (never calls setCost) and Informed RRT* differ only after the first solution.
//
// All randomness goes through the caller's std::mt19937_64 (one RNG per run).
// Same seed + same calls → same samples on the same standard library; std
// distributions differ between libstdc++ and libc++, so compare runs in Docker.

#include <algorithm>
#include <cmath>
#include <random>

#include <Eigen/Core>
#include <Eigen/LU>  // determinant()
#include <Eigen/SVD>

#include "imp/types.hpp"

namespace imp {

// Volume of the unit ball in R^d: ζ_d = π^{d/2} / Γ(d/2 + 1).
inline double unitBallVolume(int d) {
  constexpr double kPi = 3.14159265358979323846;
  return std::pow(kPi, d / 2.0) / std::tgamma(d / 2.0 + 1.0);
}

template <int D>
class UniformSampler {
 public:
  UniformSampler(const Box<D>& bounds, const State<D>& goal, double goalBias)
      : bounds_(bounds), goal_(goal), goalBias_(goalBias) {}

  // x_goal with probability goalBias, otherwise a uniform point of X.
  State<D> sample(std::mt19937_64& rng) const {
    return pickGoal(rng) ? goal_ : sampleBox(rng);
  }

  // One U(0,1) draw, always consumed (keeps RNG streams aligned between samplers).
  bool pickGoal(std::mt19937_64& rng) const {
    return std::uniform_real_distribution<double>(0.0, 1.0)(rng) < goalBias_;
  }

  // Uniform point of X, no goal bias.
  State<D> sampleBox(std::mt19937_64& rng) const {
    State<D> x;
    for (int i = 0; i < D; ++i) {
      x[i] = std::uniform_real_distribution<double>(bounds_.lo[i], bounds_.hi[i])(rng);
    }
    return x;
  }

  bool inBounds(const State<D>& x) const {
    return (x.array() >= bounds_.lo.array()).all() && (x.array() <= bounds_.hi.array()).all();
  }

  const Box<D>& bounds() const { return bounds_; }

 private:
  Box<D> bounds_;
  State<D> goal_;
  double goalBias_;
};

template <int D>
class HyperellipsoidSampler {
 public:
  using Matrix = Eigen::Matrix<double, D, D>;

  HyperellipsoidSampler(const Box<D>& bounds, const State<D>& start, const State<D>& goal,
                        double goalBias)
      : uniform_(bounds, goal, goalBias),
        start_(start),
        goal_(goal),
        center_((start + goal) / 2.0),
        cMin_(distance<D>(start, goal)),
        rotation_(rotationToWorld(start, goal)),
        boxMeasure_((bounds.hi - bounds.lo).prod()) {}

  // Called by the planner whenever c_best decreases. ∞ (or NaN) = no solution →
  // plain uniform sampling. Values below c_min can only come from rounding and
  // are clamped to c_min, so the radii never become NaN.
  void setCost(double cBest) {
    if (!(cBest < kInf)) {
      cBest_ = kInf;
      measure_ = kInf;
      return;
    }
    cBest_ = std::max(cBest, cMin_);
    const double r1 = cBest_ / 2.0;
    const double r2 = std::sqrt((cBest_ - cMin_) * (cBest_ + cMin_)) / 2.0;
    radii_.setConstant(r2);
    radii_[0] = r1;
    measure_ = unitBallVolume(D) * r1 * std::pow(r2, D - 1);
    // Sample whichever region is smaller, reject against the other one. Both give
    // the uniform distribution on X ∩ ellipsoid; this keeps the rejection rate low.
    direct_ = measure_ < boxMeasure_;
  }

  State<D> sample(std::mt19937_64& rng) const {
    if (uniform_.pickGoal(rng)) return goal_;
    if (!hasSolution()) return uniform_.sampleBox(rng);
    if (direct_) {
      for (;;) {
        const State<D> x = rotation_ * radii_.cwiseProduct(sampleUnitBall(rng)) + center_;
        if (uniform_.inBounds(x)) return x;
      }
    }
    for (;;) {
      const State<D> x = uniform_.sampleBox(rng);
      if (inInformedSet(x)) return x;
    }
  }

  // ‖x − x_s‖ + ‖x_g − x‖ ≤ c_best (true everywhere while there is no solution).
  bool inInformedSet(const State<D>& x) const {
    return distance<D>(x, start_) + distance<D>(goal_, x) <= cBest_;
  }

  bool hasSolution() const { return cBest_ < kInf; }
  double cost() const { return cBest_; }
  double cMin() const { return cMin_; }
  // Lebesgue measure of the whole informed ellipsoid (not clipped to X); ∞ without
  // a solution. measure() / boxMeasure() bounds P(uniform sample of X is informed).
  double measure() const { return measure_; }
  double boxMeasure() const { return boxMeasure_; }
  // true: sample the ellipsoid, reject outside X. false: sample X, reject outside
  // the ellipsoid (ellipsoid at least as large as X).
  bool samplesEllipsoidDirectly() const { return hasSolution() && direct_; }

 private:
  // C = U · diag(1, …, 1, det U · det V) · Vᵀ from the SVD of a1 · e1ᵀ (Alg. 2):
  // maps the first axis onto the start→goal direction. Computed once — the foci
  // never change. start == goal: the ellipsoid is a ball, any rotation works.
  static Matrix rotationToWorld(const State<D>& start, const State<D>& goal) {
    const double cMin = distance<D>(start, goal);
    if (cMin == 0.0) return Matrix::Identity();
    Matrix m = Matrix::Zero();
    m.col(0) = (goal - start) / cMin;
    Eigen::JacobiSVD<Matrix> svd(m, Eigen::ComputeFullU | Eigen::ComputeFullV);
    State<D> d = State<D>::Ones();
    d[D - 1] = svd.matrixU().determinant() * svd.matrixV().determinant();
    return svd.matrixU() * d.asDiagonal() * svd.matrixV().transpose();
  }

  // Uniform in the unit ball: normalised Gaussian direction × U^{1/D} radius.
  static State<D> sampleUnitBall(std::mt19937_64& rng) {
    std::normal_distribution<double> gauss(0.0, 1.0);
    State<D> v;
    double norm = 0.0;
    do {
      for (int i = 0; i < D; ++i) v[i] = gauss(rng);
      norm = v.norm();
    } while (norm == 0.0);
    const double r = std::pow(std::uniform_real_distribution<double>(0.0, 1.0)(rng), 1.0 / D);
    return v * (r / norm);
  }

  UniformSampler<D> uniform_;
  State<D> start_;
  State<D> goal_;
  State<D> center_;
  double cMin_;
  Matrix rotation_;
  double boxMeasure_;

  double cBest_ = kInf;
  double measure_ = kInf;
  State<D> radii_ = State<D>::Zero();  // L = diag(radii_)
  bool direct_ = false;
};

}  // namespace imp
