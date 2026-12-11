cmake_minimum_required(VERSION 3.16)
project(specfold LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

option(SPECFOLD_ASAN "Build with AddressSanitizer" OFF)

add_executable(fft_solve
  src/main_fft.cpp
  src/buffer.cpp
  src/bitrev.cpp
  src/twiddle.cpp
  src/butterfly.cpp
  src/window.cpp
  src/normalize.cpp
  src/spectrum.cpp
  src/err_metric.cpp
  src/mid_event.cpp
  src/dual_book.cpp
  src/batch_gate.cpp
  src/io_seal.cpp
)
target_include_directories(fft_solve PRIVATE include)

if(SPECFOLD_ASAN)
  target_compile_options(fft_solve PRIVATE -O1 -g -fsanitize=address -fno-omit-frame-pointer)
  target_link_options(fft_solve PRIVATE -fsanitize=address)
else()
  target_compile_options(fft_solve PRIVATE -O2 -g)
endif()
