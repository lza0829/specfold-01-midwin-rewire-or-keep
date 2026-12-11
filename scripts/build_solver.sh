#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BUILD="$ROOT/build"
mkdir -p "$BUILD"
cmake -S "$ROOT/solver" -B "$BUILD/normal" -DSPECFOLD_ASAN=OFF
cmake --build "$BUILD/normal" -j
cmake -S "$ROOT/solver" -B "$BUILD/asan" -DSPECFOLD_ASAN=ON
cmake --build "$BUILD/asan" -j
echo "built normal=$BUILD/normal/fft_solve asan=$BUILD/asan/fft_solve"
