#!/bin/sh
# Compiles the rules without Unreal, checks them, and plays three whole games side by side.
set -e
cd "$(dirname "$0")"
OUT=$(mktemp -d)
g++ -std=c++17 -O2 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined sim_test.cpp ../Source/WineYard/Core/Wine*.cpp ../Source/WineYard/Core/Crew.cpp -o "$OUT/sim"
for n in "" 1 2 3; do ("$OUT/sim" $n > "$OUT/log$n" 2>&1 || echo "$n" >> "$OUT/failed") & done
wait
cat "$OUT"/log*
test ! -e "$OUT/failed" && echo "alles goed"
