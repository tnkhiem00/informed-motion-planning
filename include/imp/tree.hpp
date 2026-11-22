#pragma once

// Search tree for RRT*: parent/child links and cost-to-come g(v)
// (spec: docs/superpowers/specs/2026-11-22-tree-design.md).
// Node ids are sequential from 0 (root = 0) and match the ids given to KdTree.

#include <algorithm>
#include <cassert>
#include <vector>

#include "imp/types.hpp"

namespace imp {

template <int D>
class Tree {
 public:
  explicit Tree(const State<D>& root) {
    state_.push_back(root);
    parent_.push_back(-1);
    cost_.push_back(0.0);
    children_.emplace_back();
  }

  // Appends a leaf under `parent`; its cost is cost[parent] + edge length.
  int add(const State<D>& q, int parent) {
    const int id = size();
    state_.push_back(q);
    parent_.push_back(parent);
    cost_.push_back(cost_[parent] + distance<D>(q, state_[parent]));
    children_.emplace_back();
    children_[parent].push_back(id);
    return id;
  }

  // Re-links v under newParent and shifts the cost of v and every descendant
  // by (newCost - cost[v]). The caller supplies newCost (normally
  // cost[newParent] + edge length). Iterative DFS: deep trees must not
  // overflow the stack.
  void changeParent(int v, int newParent, double newCost) {
    assert(v > 0 && v < size());
    // Cycle guard (debug only): newParent must not lie in the subtree of v.
    // ponytail: O(depth) check in debug only; RRT* guarantees validity in release.
    for (int u = newParent; u != -1; u = parent_[u]) assert(u != v);

    auto& old = children_[parent_[v]];
    old.erase(std::find(old.begin(), old.end(), v));
    parent_[v] = newParent;
    children_[newParent].push_back(v);

    const double delta = newCost - cost_[v];
    std::vector<int> stack{v};
    while (!stack.empty()) {
      const int u = stack.back();
      stack.pop_back();
      cost_[u] += delta;
      stack.insert(stack.end(), children_[u].begin(), children_[u].end());
    }
  }

  int size() const { return static_cast<int>(state_.size()); }
  const State<D>& state(int v) const { return state_[v]; }
  int parent(int v) const { return parent_[v]; }
  double cost(int v) const { return cost_[v]; }
  const std::vector<int>& children(int v) const { return children_[v]; }

  // States from v up to the root (v first, root last).
  std::vector<State<D>> pathToRoot(int v) const {
    std::vector<State<D>> path;
    for (; v != -1; v = parent_[v]) path.push_back(state_[v]);
    return path;
  }

 private:
  std::vector<State<D>> state_;
  std::vector<int> parent_;
  std::vector<double> cost_;
  std::vector<std::vector<int>> children_;
};

}  // namespace imp
