#include "specfold/batch_gate.hpp"

namespace specfold {

SolveReport merge_batch(const std::vector<SolveReport>& parts, const std::string& mode) {
  SolveReport out;
  out.err_cap = 0.0;
  if (parts.empty()) {
    out.ok = false;
    out.summary = "成批无条目";
    return out;
  }
  int bad = 0;
  double max_e = 0.0;
  for (const auto& p : parts) {
    if (!p.ok) ++bad;
    if (p.max_abs_err > max_e) max_e = p.max_abs_err;
    if (p.err_cap > out.err_cap) out.err_cap = p.err_cap;
  }
  out.max_abs_err = max_e;
  if (mode == "all_must_pass") {
    out.ok = bad == 0;
    out.summary = out.ok ? "成批全部过关" : "成批存在未过条目";
  } else if (mode == "cut_bad") {
    out.ok = bad < static_cast<int>(parts.size());
    out.summary = out.ok ? "成批已切除坏条后仍有存活" : "成批全灭";
  } else {
    out.ok = bad == 0;
    out.summary = out.ok ? "成批通过" : "成批未通过";
  }
  out.lines.push_back("条目数=" + std::to_string(parts.size()));
  out.lines.push_back("未过数=" + std::to_string(bad));
  out.lines.push_back("最大偏差=" + std::to_string(max_e));
  return out;
}

}  // namespace specfold
