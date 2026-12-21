#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -fPIC -Wall -Wextra -shared -o vox.so vox.cpp
