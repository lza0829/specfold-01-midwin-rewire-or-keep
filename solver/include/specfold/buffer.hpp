#pragma once
#include "specfold/types.hpp"
#include <string>

namespace specfold {
Signal load_signal(const std::string& path);
void save_signal(const Signal& s, const std::string& path);
CaseMeta load_meta(const std::string& path);
}  // namespace specfold
