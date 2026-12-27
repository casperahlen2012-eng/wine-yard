# Tractors, tools and water

Cute, flat-coloured models made by `Art/Blender/machines/` (`python3 build.py`, needs `pip install bpy`), exported to
`Art/Models/Machines`. Colours: `Art/Blender/looks_machines.py` (`Toy...`). Tools are 400 to 6,400 triangles, tractors 12,000 to 16,000.

- `python3 build.py Tractor --look /tmp/pictures --view=-140,25` renders the machines with "Tractor" in their name.
- Every moving piece is its own mesh with its origin at the joint. `build.py` also writes `machines/rigs.json` (for scripts)
  and `Source/WineYard/Machines/MachineRigs.inl` (for the game). Never edit those two by hand.

## In the game
`UWYMachineComponent` (`Source/WineYard/Machines/WYMachine.h`) builds a machine and animates it from its own movement:

```cpp
Tractor->Build(UWYMachineComponent::TractorForLevel(1));   // 0 wreck, 1 repaired, 2 modern, 3 self-driving
Trailer->Build("Trailer");
Tractor->Couple(Trailer);        // follows behind, swings in corners
Tractor->SetWorking(true);       // fan, rotor, disc; mounted tools go down
Tractor->SetLoad(0.6f);          // grapes in the trailer
Tractor->SetTip(1.f);            // tips and opens the tailgate
Tractor->Drive(Speed, Degrees);  // optional: steer the front wheels yourself
Plough->SetLift(0.f);            // optional, on the implement: 0 in the ground, 1 up for the road
```

Machines: TractorOldWreck, TractorOld, TractorModern, TractorRobot, Harvester; implements Plough, Mulcher, Spreader, Sprayer,
Trailer; water PumpHand, RainBarrel, Sprinkler, DripStation, DripHose (2 m, repeat along X), SprayDrone.
The harvester needs a row of vines at most 0.9 m wide and 1.75 m high.

## Hand tools
`SM_Tool_<Name>` is grandma's old one, `SM_Tool_<Name>_New` the bought one: Secateurs, Hoe, Spade, Scythe, Rake, WateringCan,
Sprayer, SeedBag, Bucket, Crate, CrateFull, Basket, BasketFull, Wheelbarrow, HorsePlough (the last two have a `_Wheel`).
The right hand is at the origin and the handle runs along Z: long tools work toward -Z, secateurs toward +Z, the front faces
Blender +Y. Crate, wheelbarrow and plough have their origin between the hands, sprayer and basket at the back panel.
