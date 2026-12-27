#!/bin/sh
# Checks where the winemaking equipment stands: sh Tests/run_equipment.sh
set -e
cd "$(dirname "$0")/.."
g++ -std=c++17 -O1 -Wall -Wextra -ISource/WineYard Source/WineYard/Core/*.cpp Source/WineYard/Equipment/EquipmentLayout.cpp Tests/equipment_test.cpp -o "${TMPDIR:-/tmp}/wy_equipment_test"
"${TMPDIR:-/tmp}/wy_equipment_test" | python3 Tests/equipment_check.py
