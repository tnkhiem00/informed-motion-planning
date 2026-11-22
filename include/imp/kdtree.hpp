#pragma once

// Incremental kd-tree over R^D (spec: docs/superpowers/specs/2026-11-22-kdtree-design.md).
// Points are stored with a caller-supplied integer id. L2 metric.

#include <cmath>
#include <cstddef>
#include <vector>

#include "imp/types.hpp"

namespace imp {

template <int D>
class KdTree {
 public:
  void insert(const State<D>& p, int id) {
    const int idx = static_cast<int>(nodes_.size());
    nodes_.push_back(Node{p, id, -1, -1});
    if (root_ < 0) {
      root_ = idx;
      return;
    }
    int cur = root_;
    for (int depth = 0;; ++depth) {
      const int axis = depth % D;
      int& child = (p[axis] < nodes_[cur].p[axis]) ? nodes_[cur].left
                                                   : nodes_[cur].right;
      if (child < 0) {
        child = idx;
        return;
      }
      cur = child;
    }
  }

  // Id of the closest stored point, or -1 if empty.
  int nearest(const State<D>& q) const {
    int best = -1;
    double best2 = kInf;
    nearestRec(root_, 0, q, best, best2);
    return best < 0 ? -1 : nodes_[best].id;
  }

  // Ids of all points with ||p - q|| <= r; `out` is cleared first.
  void near(const State<D>& q, double r, std::vector<int>& out) const {
    out.clear();
    nearRec(root_, 0, q, r, out);
  }

  std::size_t size() const { return nodes_.size(); }
  bool empty() const { return nodes_.empty(); }

 private:
  struct Node {
    State<D> p;
    int id;
    int left = -1;
    int right = -1;
  };

  void nearestRec(int n, int depth, const State<D>& q, int& best,
                  double& best2) const {
    if (n < 0) return;
    const Node& nd = nodes_[n];
    const double d2 = (nd.p - q).squaredNorm();
    if (d2 < best2) {
      best2 = d2;
      best = n;
    }
    const int axis = depth % D;
    const double diff = q[axis] - nd.p[axis];
    const int nearSide = diff < 0 ? nd.left : nd.right;
    const int farSide = diff < 0 ? nd.right : nd.left;
    nearestRec(nearSide, depth + 1, q, best, best2);
    if (diff * diff < best2) nearestRec(farSide, depth + 1, q, best, best2);
  }

  void nearRec(int n, int depth, const State<D>& q, double r,
               std::vector<int>& out) const {
    if (n < 0) return;
    const Node& nd = nodes_[n];
    if ((nd.p - q).squaredNorm() <= r * r) out.push_back(nd.id);
    const int axis = depth % D;
    const double diff = q[axis] - nd.p[axis];
    const int nearSide = diff < 0 ? nd.left : nd.right;
    const int farSide = diff < 0 ? nd.right : nd.left;
    nearRec(nearSide, depth + 1, q, r, out);
    if (std::abs(diff) <= r) nearRec(farSide, depth + 1, q, r, out);
  }

  std::vector<Node> nodes_;
  int root_ = -1;
};

}  // namespace imp
