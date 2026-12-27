# Estate buildings

Scripts: `Art/Blender/buildings.py` (one building per tile), `yard.py` (loose pieces), `winery_room.py` (inside of the house), all built from `cute.py`. Colours are in `looks_estate.py`. Models go to `Art/Models/Estate`.

- Tree crowns may reach 10.4 m, above the heads of people on the edge path. Everything on the ground stays within 9.5 m.
- A tile is a hexagon with corner radius 12 m and corners on +X and -X. A building model has its origin in the middle of the tile, its front on -X, and holds its own dressing. It has no ground: the terrain draws that. Turn it in steps of 60 degrees.
- `SM_WindMachine_Sails` turns around X on `SM_WindMachine`, with its hub at (0.0575, 0.46, 8.4525) m.
- `SM_ToolShed_A/B/C` are the three levels of the shed. `SM_BuildSite` stands on a tile for a moment before the new building pops up. `SM_Yard_*` are decorations.
- `SM_Winery_Room` runs from x -5 to 5 and y -8 to 8, with its origin on the floor. It is open towards -X, where the camera is. The door is at x -1.2 in the left wall and the walkway at x -2 to -0.5 stays free. AWYEquipment fills it. `SM_Winery_Backdrop` goes at the same place.

Check your work with `python buildings.py SM_Bees --shots` (picture in /tmp/shots) or `python showcase.py island.png`.

`AWYEstate` places all of this. It also turns the sails (faster during frost) and lights the winery room while the player is inside. The sheds, `SM_WeatherStation`, `SM_Fountain` and `SM_Yard_*` have no rules yet, so the game does not show them.

Unreal hides the back of every face. Render with backfaces in a loud colour after changing `cute.py`, because Blender does not show such mistakes.
