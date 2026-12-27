#!/bin/sh
# Checks how workers, tractors, visitors and animals move, without Unreal.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -fsanitize=address,undefined \
  -I../Source/WineYard crew_test.cpp ../Source/WineYard/Core/Crew.cpp ../Source/WineYard/Crew/CrewStage.cpp -o /tmp/wineyard_crew_test && /tmp/wineyard_crew_test
