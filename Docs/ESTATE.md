# Estate buildings

Scripts: `Art/Blender/buildings.py` (one building per tile), `yard.py` (loose pieces), `winery_room.py` (inside of the house), all built from `cute.py`. Colours are in `looks_estate.py`. Models go to `Art/Models/Estate`.

- A tile is a hexagon with corner radius 12 m and corners on +X and -X. A building model has its origin in the middle of the tile, its front on -X, and holds its own dressing. It has no ground: the terrain draws that. Turn it in steps of 60 degrees.
- `SM_FrostFan` turns around X on `SM_FrostGuard`, with its hub at (0.0575, 0.46, 8.4525) m.
- `SM_ToolShed_A/B/C` are the three levels of the shed. `SM_BuildSite` stands on a tile while a building goes up. `SM_Yard_*` are decorations.
- `SM_Winery_Room` runs from x -5 to 5 and y -8 to 8, with its origin on the floor. It is open towards -X, where the camera is. The door is at x -1.2 in the left wall and the walkway at x -2 to -0.5 stays free. AWYEquipment fills it. `SM_Winery_Backdrop` goes at the same place.

Check your work with `python buildings.py SM_Bees --shots` (picture in /tmp/shots) or `python showcase.py island.png`.
