#include "specfold/mid_event.hpp"

namespace specfold {

void apply_mid_event(Signal& x, const std::string& mode) {
  if (mode == "none" || mode.empty()) return;
  if (mode == "wipe") {
    for (auto& c : x) c = Complex{0.0, 0.0};
    return;
  }
  if (mode == "hold") {
    // keep buffer as-is
    return;
  }
  // unknown modes ignored for baseline; forks can redefine
}

}  // namespace specfold
