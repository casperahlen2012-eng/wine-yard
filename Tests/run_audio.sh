#!/bin/sh
# Checks what can be heard when, without Unreal.
cd "$(dirname "$0")" && g++ -std=c++17 -O1 -g -Wall -Wextra -Wno-missing-field-initializers -Wno-format-extra-args -fsanitize=address,undefined \
  -I../Source/WineYard audio_test.cpp ../Source/WineYard/Audio/SoundModel.cpp -o /tmp/wineyard_audio_test && /tmp/wineyard_audio_test
