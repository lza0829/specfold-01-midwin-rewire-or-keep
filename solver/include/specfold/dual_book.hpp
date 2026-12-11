#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {
Signal pick_dual_book(const Signal& a, const Signal& b, const std::string& lock);
}  // namespace specfold
