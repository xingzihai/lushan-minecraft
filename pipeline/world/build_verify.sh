#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
g++ -std=c++17 -O3 -Wall -Wextra -fPIC -shared -o inspect-world.so inspect.cpp
