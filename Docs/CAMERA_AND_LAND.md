# Camera, controls and land

| File | What |
|---|---|
| `Core/ViewRig` | Movement of the view, without Unreal. Smoothing does not depend on the frame rate |
| `Core/Placement` | What the cursor points at, jobs over several fields, the outline of the estate |
| `Camera/WYCameraPawn` | The camera. `GlideTo(metres, distance)` and `FocusOn(metres)` look at a place |
| `Camera/WYPlayerController` | Mouse and keys. `GetPointer()` says what the mouse is doing; `Hint` is the text to show beside the cursor |
| `Land/WYLand` | Wall, corner pillars, signs, opening of new land, building in hand, lit-up fields |
| `Tools/Unreal/land_view.hlsl` | The overlay: one pass over the picture that draws on the ground by world position |

`Tests/run_view.sh` checks the two Core files. `Tests/check_shader.sh` checks the overlay (needs glslang-tools).

## Controls
| Input | Does |
|---|---|
| WASD, arrows, edge of the screen | Move; Shift is faster |
| Middle button, or left button with no tool | Drag the land |
| Right button, drag | Turn and tilt |
| Q, E | Turn 45 degrees |
| Wheel, PageUp, PageDown | Zoom; the wheel zooms to the cursor |
| Left click | Select, or use the tool in hand |
| Left drag with a field tool | Do the job on a whole rectangle, nearest field first, as far as the money goes |
| Double click | Go there; on a worker: walk along |
| R | Turn the building in hand |
| F, Home | Look at the selection, look at the house |
| Short right click | Put the tool away, then drop the selection |

## Buildings
`Sim::sites[b]` is where a building stands and `turn` its quarter turns, clockwise from above. `Sim::footprint(b)` already
swaps the sides. A `Build` tool in `UWYGame` starts placing; `Sim::build(b)` picks the usual place, or a free one close by.
Land under a building becomes part of the yard.
