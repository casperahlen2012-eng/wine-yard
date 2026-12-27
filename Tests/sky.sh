#!/bin/sh
# Compiles the sky model without Unreal and checks it. With an argument it prints every day of one year.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined \
  -I../Source/WineYard sky_test.cpp ../Source/WineYard/Sky/SkyModel.cpp -o /tmp/wineyard_sky && /tmp/wineyard_sky "$@"
