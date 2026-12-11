#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {
void apply_window(Signal& x, const std::string& mode);
}  // namespace specfold
