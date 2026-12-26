# How the parts fit together

Unreal Engine 5.9.0, C++, Windows. Target PC: RTX 3060 Ti (8 GB), i7-11700K, 32 GB. Goal: 60 fps at 1440p with TSR.
All player-facing text is Dutch. Code, comments and commits are English.

## Branches
Branch from `claude/project-thread-648ch7`, open a pull request back into it, and keep to your own files. The lead merges
and runs all builds on the PC. Before a pull request: `Tests/run.sh` passes and nothing outside your area has changed.

## Folders
| Path | What |
|---|---|
| `Source/WineYard/Core/` | The rules, plain C++17 without Unreal. `Tests/run.sh` checks them. Shared: ask the lead before changing `WineSim.*` or `WineData.cpp` |
| `Source/WineYard/Game/` | `UWYGame` (the hub) and `AWYGameMode`. Lead |
| `Source/WineYard/<Area>/` | One folder per part: Vineyard, Estate, Equipment, Crew, Terrain, Sky, Camera, Land, UI, Audio, Story |
| `Art/Blender/<area>.py` or `Art/Blender/<area>/` | Scripts that make the models |
| `Art/Models/<Area>/SM_*.glb` | Exported models. Mesh names are unique in the whole game |
| `Art/Textures/T_<Surface>_D.jpg, _N.jpg, _M.jpg` | Colour, DirectX normal, and AO/roughness/metallic (R/G/B). 2K, tileable, CC0 |
| `Art/Audio/*.wav` | Sound, 48 kHz |
| `Content/Generated/` | Made on the PC by `Tools/setup.bat`. Never committed, never edited by hand |

No Git LFS: keep every file under 25 MB. `.uasset` files are not committed; everything is made from source.

## Space
- Rules: metres. Unreal: centimetres. `UWYGame::ToWorld(x, y, height)` converts and adds the ground height.
- X forward (up on the screen in the default view), Y right, Z up. **Y is not flipped**: Unreal = metres x 100.
- The default camera looks along +X. The courtyard is x 0..100, y -40..40. The house stands at (62, 0) and faces -X.
- World 600 x 600 m, 6 x 6 tiles of 100 m, 30 x 30 plots of 20 m, lanes of 3.6 m between plots.
- Ground height is `wy::terrainHeight(x, y)`; `Art/Blender/terrain.py` has to use the same formula.
- Building positions come from `WineData.cpp`: `x, y` is the centre, `halfX, halfY` the footprint after turning.

## Models
- Use `Art/Blender/kit.py` (`pip install bpy`). You write in game space (metres, X forward, Y right, Z up) and call
  `Mesh.export("<Area>")`. The kit handles mirroring for Blender and glTF. If you do not use the kit: Blender y = -game y.
- Origin: centre of the footprint, on the ground. **Buildings are modelled in their final direction**: the front already
  faces the courtyard, so the game places them without rotation. Loose props and machines have their front or nose on +X.
- UVs are in metres (1 unit = 1 metre). Material slots carry a name from `Art/Blender/looks.py`: photo, metres per photo,
  colour, roughness, metallic. Add your own slots in `Art/Blender/looks_<area>.py`. Do not put textures in the glb.
- Vertex colours are not used. Ambient occlusion comes from Lumen and the `_M` map.
- Nanite is on for everything. Real geometry (tiles, slats, leaves) is better than masked cards. Guide: hero building
  300k triangles, building 150k, prop 5-30k, a leaf 2-12 triangles.
- `masonry.py` has walls with openings, cut stone, windows, shutters, doors, quoins and tiled roofs. Use it, so that every
  building belongs to the same village.
- Palette of the house: `WallHouse` (warm rubble), `WallRustic` (barn, garden walls), `Limestone` (trim), `RoofTile`,
  `Shutter` (faded grey-green), `Paint` (window frames), `Iron`.

## Unreal side
- Classes start with `WY`. The hub is `UWYGame::Get(this)`; it owns `wy::Sim` (`GetSim()`), `Speed`, the selection, the
  tool in hand, saving, and the signals `OnNote, OnPlotsChanged, OnNewDay, OnLoaded, OnSelectionChanged, OnToolChanged, OnRefused`.
- Actions go through the rules: `Game->Try(Game->GetSim().build(...))`. Never change Sim state directly.
- `AWYGameMode` spawns one actor per part, found by class name, so nobody has to edit a shared list:
  `AWYTerrain, AWYSky, AWYVineyard, AWYEstate, AWYEquipment, AWYCrew, AWYLand, AWYAudio, AWYStory`, plus
  `AWYCameraPawn`, `AWYPlayerController` and `AWYHud`. Use exactly these names.
- `UWYGame::Mesh("SM_...")` and `Material("Slot")` load generated assets. Handle a null: a missing model must not crash.
- Interface: Slate in C++. Input: Enhanced Input made in C++.
- Clicks: pick by position with `wy::Sim::plotAt`, building footprints and worker positions. Actors need no tags.
- `MPC_World` scalars that every material reads: `Autumn, Leaf, Wetness, Snow, Dryness, Wind, Frost, Night`. `AWYSky` writes them with
  `SetWorldScalar`. It also sets the exposure; nobody else does. Full sun is about 10 lux, so lamps look right at 2 to 15 candela.
- Who draws what: Vineyard draws plots, vines and field cover; Estate draws the house, barn and all buildings in the
  `Building` table (`SM_<Building>`); Equipment draws presses, tanks and barrels; Crew draws people, animals and tractors.

- `UWYGame` is the only reader of `Sim.notes`; it sends each one through `OnNote`. After each step it sends `OnAdvanced`.
- A part with its own state calls `Game->RegisterSaved("name", Write, Read)` in BeginPlay and is saved in the same file.
- Vine rows run along X: 8 rows spaced over Y, 14 vines each. `AWYTerrain` shows the state of the ground (ploughed, wet)
  in its material; `AWYVineyard` places everything that grows in a plot, weeds and brambles included.

## Import scripts
`Tools/Unreal/import_assets.py` imports every `SM_*.glb` in `Art/Models` and makes `MI_<Slot>` for every slot in the looks
files. A part that needs more (skeletons, animations, its own material, sounds) adds `Tools/Unreal/<area>_setup.py`;
`setup.bat` runs all of those afterwards, in alphabetical order. Write to `/Game/Generated/<Area>/`.
Files that the game reads loose (fonts, icons) go in `Content/<Area>/`.

## On the PC
`Tools\setup.bat` builds the editor target, imports `Art/` and makes the map. `Tools\play.bat` starts the game.
