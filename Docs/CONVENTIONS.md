# How the parts fit together

Unreal Engine 5.9.0, C++, Windows. Target PC: RTX 3060 Ti (8 GB), i7-11700K, 32 GB. Goal: 60 fps at 1440p.
All player-facing text is Dutch. Code, comments and commits are English.

## The game
A cute miniature world of hexagon tiles, seen from above at an angle. Every tile has **one purpose**. The player starts with
four: grandmother's small house, her old vines and two overgrown fields, with 200 euros. Clicking a field plants, cares and
harvests. Clicking the house opens the winery inside it. Work earns xp; levels unlock tiles (the tractor barn at 10), grape
varieties and upgrades. The winemaking follows the real year: grapes are ripe in September, and a good wine has to wait for that.

## Look
- Cute and stylised, like a toy village: chunky shapes, slightly wobbly, oversized roofs, soft bevels, big heads on people
  and animals (about 2.5 heads tall). Warm sunlight, soft shadows, a light tilt-shift blur at the edges of the picture.
- Flat warm colours from `Art/Blender/looks.py`. No photo textures. Small drawn textures (labels, signs) are fine.
- Triangles: building tile 5-25k, prop 0.2-4k, person 3-6k, one vine 1-3k. Nanite is on for static models.
- Real knowledge stays: tools, machines and the order of the work are right, only their shapes are cute.

## Tiles
- Corner radius **12 m**, two corners on +X and -X. Axial (q, r): `x = 18 q`, `y = 20.785 (r + q / 2)`. The house is (0, 0).
- One index everywhere: `wy::Sim::index(q, r)`, `qOf`, `rOf`, `tileAt(x, y)`, `centre`, `corner(tile, 0..5)`,
  `neighbour(tile, side 0..5)`. Nobody else writes these formulas again.
- The land is flat at height 0, the water lies at -1.0 m. The world has radius 12 tiles.
- `Tile.turn` is 0..5 steps of 60 degrees from +X towards +Y (positive yaw in Unreal).
- A tile model has its origin at the tile centre, stays within 9.5 m, has no ground, and its front on -X, towards the camera.
- Fields: 6 ridges along X, 2.6 m apart and 0.25 m high, inside a radius of 9.2 m. Rows and vines: `rowY`, `rowHalfLength`, `vinesInRow`.
- People walk over the pebble paths on the tile edges.

| Tile (`wy::Kind`) | Level | Model | Effect |
|---|---|---|---|
| House | start | SM_House_0 .. 3 (toy.py has the shared shapes) | the winery is inside |
| Field | 1 | drawn by Vineyard | vines |
| Market | 2 | SM_Market | sells a few bottles each week |
| Bees | 3 | SM_Bees | 12% more grapes next door |
| WorkerHouse | 4 | SM_WorkerHouse | two workers |
| Sheep | 5 | SM_SheepPen | keep neighbours free of weeds |
| WaterTower | 6 | SM_WaterTower | waters neighbours |
| Orchard | 7 | SM_Orchard | less frost and hail next door |
| BarrelCellar | 8 | SM_BarrelCellar | eight more barrels |
| TractorBarn | 10 | SM_TractorBarn | needed for the tractor |
| TankHall | 12 | SM_TankHall | 1,500 litres |
| TastingRoom | 14 | SM_TastingRoom | guests buy the best bottles |
| Nursery | 16 | SM_Nursery | cheaper and faster young vines |
| WindMachine | 18 | SM_WindMachine | keeps frost away next door |
| Chapel | 20 | SM_Chapel | reputation |
| Solar | 22 | SM_Solar | halves the fixed costs |
| Castle | 25 | SM_Castle | more guests |

Varieties and upgrades have their own levels; see `WineData.cpp`. `Sim::unlocksAt(level)` gives the names.

## Calendar
12 months of 30 days; day 0 is 1 January; the game starts on 1 March. A day takes 3 seconds at speed 1, a year 18 minutes.
Weather changes every 4 days. Prune December to mid March; plant March to May (cuttings also in November); frost in April;
flowers in June; ripe from 6 September (Sauvignon) to early October (Cabernet); leaves fall in November.

Winery: grapes spoil after 3 days. Red: vat with skins 14 days, then the player presses it. White: press first, then 21 days.
Then 60 days of rest, then bottle or barrel. A barrel wine is best after `barrelMonths` and gets worse far beyond that.

## Levels
`Sim::xpForLevel(n)` = 38 n^1.2: 40, 85, 140, 200, 260, 325, 395, 460, 530 (level 9 to 10). In the test games, work alone reaches
level 10 after about 3.4 years, so quests should give roughly as much xp as the work does: then the tractor barn comes in year 2.
`Sim::reward(euros, xp, reputation)` and `addXp` are for quests and events. Goals, letters and the competition are not in Sim;
they belong to `wy::Story`.

## People and work
Who works, where they walk and how far a job is: `Sim.crew` (`wy::Crew`, `crew.people[0]` is the player, `crew.candidates`,
`crew.vehicles`). `Sim.jobs` says what each job is for; `Sim::progress(job)` how far it is. Wages are per month.
Hire, fire, raise and train go through Sim.

## Branches
Branch from `claude/project-thread-648ch7`, open a pull request back into it, and keep to your own files. The lead merges
and builds on the PC. Before a pull request: `Tests/run.sh` and `python3 Tests/check_models.py` pass.

## Folders
| Path | What |
|---|---|
| `Source/WineYard/Core/` | The rules, plain C++17 without Unreal. Shared: ask the lead before changing `WineSim.*` or `WineData.cpp` |
| `Source/WineYard/Game/` | `UWYGame` (the hub) and `AWYGameMode`. Lead |
| `Source/WineYard/<Area>/` | One folder per part: Vineyard, Estate, Equipment, Crew, Terrain, Sky, Camera, Land, UI, Audio, Story |
| `Art/Blender/<area>.py` or `Art/Blender/<area>/` | Scripts that make the models |
| `Art/Models/<Area>/SM_*.glb` | Exported models. Names are unique in the whole game |
| `Art/Textures/T_*.png` | Drawn textures |
| `Art/Audio/*.ogg, *.flac` | Sound, 48 kHz |
| `Content/Generated/` | Made on the PC by `Tools/setup.bat`. Never committed, never edited by hand |

No Git LFS: keep every file under 10 MB. `.uasset` files are not committed; everything is made from source.

## Space and models
- Rules: metres. Unreal: centimetres. X forward (up on the screen in the default view), Y right, Z up. Y is not flipped.
- Use `Art/Blender/kit.py` (`pip install bpy`): write in game space, call `Mesh.export("<Area>")`. It mirrors for Blender and
  writes the slot names into the glb. Machines and vehicles have their nose on +X.
- Material slots carry a name from `looks.py`. Add your own in `Art/Blender/looks_<area>.py`. Vertex colours are not used.

## Unreal side
- Classes start with `WY`. The hub is `UWYGame::Get(this)`: it owns `wy::Sim` (`GetSim()`), `Speed`, the selection (one tile
  index, one worker index), the tool in hand (`Task`, `Place`, `Move`), `IsInside()`, saving, and the signals `OnNote,
  OnTilesChanged, OnNewDay, OnAdvanced, OnLoaded, OnSelectionChanged, OnToolChanged, OnInsideChanged, OnRefused`.
- Actions go through the rules: `Game->Try(Game->GetSim().place(...))`. Never change Sim state directly.
- A plain click on a field does `Sim::nextTask(tile)`. For planting the interface asks for a variety first.
- The winery room stands at `UWYGame::RoomOrigin()`, 200 m under the world, and opens towards -X. A click on the house calls
  `SetInside(true)`.
- `AWYGameMode` spawns one actor per part, found by class name: `AWYTerrain, AWYSky, AWYVineyard, AWYEstate, AWYEquipment,
  AWYCrew, AWYLand, AWYAudio, AWYStory`, plus `AWYCameraPawn`, `AWYPlayerController` and `AWYHud`. Use exactly these names.
- `UWYGame::Mesh("SM_...")` and `Material("Slot")` load generated assets. Handle a null: a missing model must not crash.
- Interface: Slate in C++. Input: Enhanced Input made in C++. Clicks: pick by position with `tileAt`; actors need no tags.
- `MPC_World` scalars that every material reads: `Autumn, Leaf, Wetness, Snow, Dryness, Wind, Frost, Night`. `AWYSky` writes them
  with `SetWorldScalar`. It also sets the exposure; nobody else does. Full sun is about 10 lux, so lamps look right at 2 to 15 candela.
- `UWYGame` is the only reader of `Sim.notes`; it sends each one through `OnNote`.
- A part with its own state calls `Game->RegisterSaved("name", Write, Read)` in BeginPlay.
- Who draws what: Terrain draws the hexagon ground, paths, fences, water, trees and the ploughed ridges; Vineyard draws all that
  grows in a field; Estate draws the house, the building tiles and the winery room; Equipment fills the room; Crew draws people,
  animals and tractors; Land draws the glow, the prices and the preview of a new tile.

## Import scripts
`Tools/Unreal/import_assets.py` imports every `SM_*.glb` and makes `MI_<Slot>` for every slot. A part that needs more adds
`Tools/Unreal/<area>_setup.py`; `setup.bat` runs those afterwards. Write to `/Game/Generated/<Area>/`.

## On the PC
`Tools\setup.bat` builds the editor target, imports `Art/` and makes the map. `Tools\play.bat` starts the game.
