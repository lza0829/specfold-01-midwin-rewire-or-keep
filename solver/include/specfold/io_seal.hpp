#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {
void save_spectrum_csv(const SpectrumPack& sp, const std::string& path);
}  // namespace specfold
