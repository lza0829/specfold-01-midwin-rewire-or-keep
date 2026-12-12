#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {

// 单一窗权整段施加（历史入口，保持兼容）。
void apply_window(Signal& x, const std::string& mode);

// 半程改窗口径。
//   rewire：整条缓冲按 new_mode 从头整段重乘（前半段的旧窗权乘积被抹去）。
//   keep  ：前 at 个样点保留 old_mode 乘积，at 之后新装入的样点乘 new_mode。
// new_mode 为 "none"/空 时退化为整段施加 old_mode。
void apply_window_switched(Signal& x,
                           const std::string& old_mode,
                           const std::string& new_mode,
                           int at,
                           const std::string& policy);

// 归一化口径名，仅接受 rewire / keep。
bool is_valid_midwin_policy(const std::string& policy);
std::string normalize_midwin_policy(const std::string& policy);

}  // namespace specfold
