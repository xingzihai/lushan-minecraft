#!/usr/bin/env bash
set -euo pipefail
if [[ $# != 2 ]]; then echo 'Usage: bash build.sh <scale4> <new.sqlite>' >&2; exit 2; fi
source_dir=$(realpath "$1")
dest=$(realpath -m "$2")
test ! -e "$dest"
test -d "$source_dir/out/Lushan4"
test -f "$source_dir/gen/palette.bin"
cd "$(dirname "$0")"
g++ -O3 -fopenmp -std=c++17 write.cpp -l:libdeflate.so.0 -lzstd -o writer
./writer "$source_dir" | python3 stream.py "$source_dir" "$dest"
