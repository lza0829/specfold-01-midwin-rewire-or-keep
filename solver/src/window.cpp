#include "specfold/window.hpp"
#include <cmath>
#include <stdexcept>

namespace specfold {

static double window_coeff(const std::string& mode, int i, int n) {
  if (mode == "rect" || mode == "none" || mode.empty()) return 1.0;
  if (mode == "hann") {
    return 0.5 * (1.0 - std::cos(2.0 * 3.14159265358979323846 * i / (n - 1)));
  }
  if (mode == "hamming") {
    return 0.54 - 0.46 * std::cos(2.0 * 3.14159265358979323846 * i / (n - 1));
  }
  throw std::runtime_error("unknown window: " + mode);
}

void apply_window(Signal& x, const std::string& mode) {
  const int n = static_cast<int>(x.size());
  if (mode == "rect" || mode == "none") return;
  for (int i = 0; i < n; ++i) {
    const double w = window_coeff(mode, i, n);
    x[i].re *= w;
    x[i].im *= w;
  }
}

void apply_window_switched(Signal& x,
                           const std::string& old_mode,
                           const std::string& new_mode,
                           int at,
                           const std::string& policy) {
  const int n = static_cast<int>(x.size());
  // 未配置改窗：按新窗权（缺省即旧窗权）整段施加，保持常规样条原口径。
  if (new_mode == "none" || new_mode.empty()) {
    apply_window(x, old_mode);
    return;
  }
  if (at <= 0) at = 0;
  if (at > n) at = n;
  if (policy == "keep") {
    // 前半段保留改窗之前的旧窗权乘积；只有切换之后新装入的样点乘新窗权。
    for (int i = 0; i < n; ++i) {
      const double w = (i < at) ? window_coeff(old_mode, i, n)
                                : window_coeff(new_mode, i, n);
      x[i].re *= w;
      x[i].im *= w;
    }
    return;
  }
  if (policy == "rewire") {
    // 整条缓冲按新窗权从头整段重乘，抹去前半段的旧窗权乘积。
    apply_window(x, new_mode);
    return;
  }
  // 未配置策略：保留历史行为，整段施加登记窗权。
  apply_window(x, old_mode);
}

bool is_valid_midwin_policy(const std::string& policy) {
  return policy == "rewire" || policy == "keep";
}

std::string normalize_midwin_policy(const std::string& policy) {
  if (policy == "rewire" || policy == "whole" || policy == "reapply") return "rewire";
  if (policy == "keep" || policy == "front" || policy == "preserve") return "keep";
  return policy;
}

}  // namespace specfold
