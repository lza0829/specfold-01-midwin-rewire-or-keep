#pragma once
#include "specfold/types.hpp"
#include <string>
#include <vector>

namespace specfold {
SolveReport merge_batch(const std::vector<SolveReport>& parts, const std::string& mode);
}  // namespace specfold
