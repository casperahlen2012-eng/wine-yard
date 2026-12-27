#!/bin/sh
# Compiles the screens without Unreal, clicks through them, and with --shots writes pictures to /tmp/ui.
# Needs g++, libcairo2-dev and libfreetype-dev.
set -e
cd "$(dirname "$0")/../.." && mkdir -p /tmp/ui/obj
export FLAGS="-std=c++17 -O1 -g -Wall -Wextra -Wshadow -Wno-missing-field-initializers -fsanitize=address,undefined $(pkg-config --cflags cairo cairo-ft freetype2)"
ls Tests/ui/ui_test.cpp Source/WineYard/UI/Screens/*.cpp Source/WineYard/Core/*.cpp | xargs -P 4 -I{} sh -c 'g++ $FLAGS -c "$1" -o /tmp/ui/obj/$(basename "$1").o' _ {}
g++ -fsanitize=address,undefined /tmp/ui/obj/*.o $(pkg-config --libs cairo cairo-ft freetype2) -o /tmp/ui/test
ASAN_OPTIONS=detect_leaks=0 /tmp/ui/test "$@"
