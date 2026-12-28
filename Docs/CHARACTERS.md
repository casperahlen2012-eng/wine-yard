# People and animals

Made by `Art/Blender/characters/`, exported to `Art/Models/Characters/`, imported by `Tools/Unreal/characters_setup.py`
into `/Game/Generated/Characters/`. `Art/Characters/characters.json` lists every name, clip, length, speed and scale.

- **People**: `SK_Worker_0` (the player) to `_12`, `SK_Visitor_0` to `_5`. One skeleton, `SKEL_Human`, so every `A_<Clip>` fits
  everybody. All are modelled at the same height; multiply the actor scale by `scale` from the json for tall, short and the child.
- **Animals**: Sheep, SheepDark, Ram, Lamb, Cow, CowBrown, Calf, Horse, HorseHarness, Donkey, Dog, Cat, CatGrey, Hen, HenWhite,
  Rooster, Chick, Duck. Each has its own skeleton and `A_<Animal>_Idle, _Walk, _Run, _Graze, _Rest`; dogs and cats also `_Sit`, birds
  `_Flap`, horses and donkeys `_Plough`.
- Nose on +X, origin on the ground. **`A_Drive` and `A_DriveCab` have the origin on the seat.** Clips stay in place; play them at
  `real speed / speed` and the feet do not slide.
- **Tools** attach without offset to the bones `tool_r`, `tool_l`, `tool_both` (crate, wheelbarrow) and `tool_back` (sprayer).
- About 5,700 triangles a person and 3,000 to 5,700 an animal, one picture each (1024 for people, 512 for animals).

Make them again (`pip install bpy numpy scipy scikit-image pillow`): `python3 build_people.py --clips`, `python3 build_people.py`,
`python3 build_animals.py`, `python3 index.py`. Clothes and hair of each person are one line in `crew.py`; poses are in `clips.py`
and `animal_clips.py`.
