#!/bin/sh
# Compiles the hexagonal world without Unreal and checks it.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -fsanitize=address,undefined \
  land_test.cpp ../Source/WineYard/Core/WineLand.cpp -o /tmp/wineyard_land_test && /tmp/wineyard_land_test "$@"
