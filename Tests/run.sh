#!/bin/sh
# Compiles the rules and the story without Unreal, checks them, and plays three whole games of each side by side.
set -e
cd "$(dirname "$0")"
OUT=$(mktemp -d)
CORE=../Source/WineYard/Core
FLAGS="-std=c++17 -O2 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined"
g++ $FLAGS sim_test.cpp $CORE/Wine*.cpp $CORE/Crew.cpp -o "$OUT/sim" & SIM=$!
g++ $FLAGS story_test.cpp $CORE/*.cpp -o "$OUT/story" & STORY=$!
wait $SIM; wait $STORY
for t in sim story; do for n in "" 1 2 3; do ("$OUT/$t" $n > "$OUT/log_$t$n" 2>&1 || echo "$t $n" >> "$OUT/failed") & done; done
wait
cat "$OUT"/log_*
if [ -e "$OUT/failed" ]; then echo "mislukt:"; cat "$OUT/failed"; exit 1; fi
echo "alles goed"
