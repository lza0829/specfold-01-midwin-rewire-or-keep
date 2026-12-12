#pragma once
#include <cstddef>
#include <string>
#include <vector>

namespace specfold {

struct Complex {
  double re{0.0};
  double im{0.0};
};

using Signal = std::vector<Complex>;

struct CaseMeta {
  int n{0};
  std::string window{"rect"};
  std::string scale{"ones_over_n"};
  std::string mid_event{"none"};
  std::string dual_lock{"a"};
  bool reject_non_pow2{true};
  // 半程改窗：加载到第 mid_at 个样点时窗权清册由 window 切换到 mid_window。
  std::string mid_window{"none"};
  int mid_at{-1};
};

struct SpectrumPack {
  std::vector<double> mag;
  std::vector<double> phase;
};

struct SolveReport {
  bool ok{false};
  double max_abs_err{0.0};
  double err_cap{0.0};
  std::string summary;
  std::vector<std::string> lines;
};

}  // namespace specfold
