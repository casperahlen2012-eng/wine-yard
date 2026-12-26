#!/bin/sh
# Compiles the game rules without Unreal and checks them.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined \
  sim_test.cpp ../Source/WineYard/Core/*.cpp -o /tmp/wineyard_test && /tmp/wineyard_test
