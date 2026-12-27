#!/bin/sh
# Compiles the look of the world without Unreal and checks it.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined \
  land_test.cpp ../Source/WineYard/Core/Wine*.cpp ../Source/WineYard/Core/Crew.cpp -o /tmp/wineyard_land_test && /tmp/wineyard_land_test
