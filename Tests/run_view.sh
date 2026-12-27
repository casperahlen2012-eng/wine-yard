#!/bin/sh
# Compiles the camera, picking and placement code without Unreal and checks it.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined \
  view_test.cpp ../Source/WineYard/Core/ViewRig.cpp ../Source/WineYard/Core/Placement.cpp -o /tmp/wineyard_view_test && /tmp/wineyard_view_test
