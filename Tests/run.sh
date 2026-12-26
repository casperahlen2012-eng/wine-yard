#!/bin/sh
# Compiles the game rules without Unreal and runs every *_test.cpp in this folder, side by side.
cd "$(dirname "$0")" || exit 1
dir=$(mktemp -d) && trap 'rm -rf "$dir"' EXIT
flags="-std=c++17 -O2 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined"
for source in ../Source/WineYard/Core/*.cpp *_test.cpp; do
  (g++ $flags -c "$source" -o "$dir/$(basename "$source" .cpp).o" || touch "$dir/failed") &
done
wait
[ -e "$dir/failed" ] && exit 1
mkdir "$dir/tests" && mv "$dir"/*_test.o "$dir/tests"
for object in "$dir"/tests/*.o; do
  name=$(basename "$object" .o)
  (g++ $flags "$object" "$dir"/*.o -o "$dir/$name" && "$dir/$name" > "$dir/$name.log" 2>&1 || touch "$dir/failed") &
done
wait
cat "$dir"/*.log
[ ! -e "$dir/failed" ]
