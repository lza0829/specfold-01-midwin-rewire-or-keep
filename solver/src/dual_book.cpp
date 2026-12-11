#include "specfold/dual_book.hpp"
#include <stdexcept>

namespace specfold {

Signal pick_dual_book(const Signal& a, const Signal& b, const std::string& lock) {
  if (lock == "a" || lock == "left") return a;
  if (lock == "b" || lock == "right") return b;
  throw std::runtime_error("unknown dual lock: " + lock);
}

}  // namespace specfold
