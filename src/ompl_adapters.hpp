#pragma once

#include <algorithm>
#include <limits>
#include <memory>
#include <mutex>
#include <utility>

#include <ompl/base/MotionValidator.h>
#include <ompl/base/ScopedState.h>
#include <ompl/base/SpaceInformation.h>
#include <ompl/base/spaces/RealVectorStateSpace.h>

#include "imp/collision_checker.hpp"

namespace imp::ompl_adapters {
namespace ob = ompl::base;

// The OMPL state passed to either conversion must belong to a RealVectorStateSpace of dimension D
template <int D>
State<D> fromOmpl(const ob::State* src) {
  State<D> result;
  std::copy_n(src->as<ob::RealVectorStateSpace::StateType>()->values, D, result.data());
  return result;
}

template <int D>
void toOmpl(const State<D>& src, ob::State* dst) {
  std::copy_n(src.data(), D, dst->as<ob::RealVectorStateSpace::StateType>()->values);
}

template <int D>
class MotionValidator final : public ob::MotionValidator {
 public:
  MotionValidator(const ob::SpaceInformationPtr& si, CollisionChecker<D>& checker)
      : ob::MotionValidator(si), checker_(checker) {}

  bool checkMotion(const ob::State* s1, const ob::State* s2) const override {
    const bool valid = checker_.isMotionValid(fromOmpl<D>(s1), fromOmpl<D>(s2));
    // OMPL 1.5 stores the outer call counters as plain unsigned integers
    std::lock_guard<std::mutex> lock(counter_mutex_);
    if (valid) ++valid_;
    else ++invalid_;
    return valid;
  }

  bool checkMotion(const ob::State* s1, const ob::State* s2,
                   std::pair<ob::State*, double>& last_valid) const override {
    if (checkMotion(s1, s2)) return true;

    // OMPL guarantees a valid start, including when there is no positive safe prefix
    const State<D> start = fromOmpl<D>(s1);
    State<D> last_state = start;
    double low = 0.0, high = 1.0;
    const auto& space = si_->getStateSpace();
    ob::ScopedState<> candidate(space);
    for (int i = 0; i < std::numeric_limits<double>::digits; ++i) {
      const double mid = low + (high - low) * 0.5;
      if (mid == low || mid == high) break;
      space->interpolate(s1, s2, mid, candidate.get());
      const State<D> q = fromOmpl<D>(candidate.get());
      if (checker_.isMotionValid(start, q)) {
        low = mid;
        last_state = q;
      } else {
        high = mid;
      }
    }
    // The output may alias either endpoint used for interpolation
    if (last_valid.first) toOmpl(last_state, last_valid.first);
    last_valid.second = low;
    return false;
  }

 private:
  CollisionChecker<D>& checker_;
  mutable std::mutex counter_mutex_;
};

// Pass the checker for this scene and keep both alive and the scene unmodified
// while the returned SpaceInformation or its validators are in use
template <int D>
ob::SpaceInformationPtr makeSpaceInformation(const Scene<D>& scene, CollisionChecker<D>& checker) {
  static_assert(D >= 2 && D <= 4);
  auto space = std::make_shared<ob::RealVectorStateSpace>(D);
  ob::RealVectorBounds bounds(D);
  for (int axis = 0; axis < D; ++axis) {
    bounds.setLow(axis, scene.bounds.lo[axis]);
    bounds.setHigh(axis, scene.bounds.hi[axis]);
  }
  space->setBounds(bounds);
  auto si = std::make_shared<ob::SpaceInformation>(space);
  si->setStateValidityChecker([&checker](const ob::State* state) {
    return checker.isValid(fromOmpl<D>(state));
  });
  si->setMotionValidator(std::make_shared<MotionValidator<D>>(si, checker));
  si->setup();
  return si;
}

}  // namespace imp::ompl_adapters
