# Sky, seasons and light

`Sky/SkyModel` (plain C++, checked by `Tests/sky.sh`) turns the date and the weather of the rules into one `sky::Look`.
`AWYSky` draws it. The materials are made by `Tools/Unreal/sky_setup.py`, the models by `Art/Blender/sky.py`.

## For other parts

- `AWYSky::Get(this)->GetLook()`: the hour that is shown, `night`, `air.rain`, `air.wind`, `snow`, `temperature` and so on.
  Use `hour` and `night` from here and not `Sim.dayPart`: a calendar day takes three seconds, so the sun keeps its own calm
  rhythm of 150 seconds at every speed, with short nights. It stands still while the game is paused.
- `OnStrike(metres, bearing)`: a lightning strike. Sound can wait `metres / 340` seconds before the thunder.
- In the winery room (`Game->IsInside()`) there is no sun, cloud, rain or fog: only a warm glow of about 1 lux and a fixed
  exposure, day and night. Lamps of 2 to 15 candela do the rest.
- `SetFlashes(false)` for players who are sensitive to flashing light.
- `MPC_World` gets `Autumn, Leaf, Wetness, Snow, Dryness, Wind, Frost, Night` every frame.
- Full sun is 10 lux and the exposure is fixed per moment, so a lamp of 2 to 15 candela only shows at dusk and at night.
- The soft edges of the miniature come from the depth of field of the camera, not from here.

## The year at a glance

| Months | What the player sees |
|---|---|
| December to February | low cool sun, snow on the ground, rime on clear mornings |
| March to May | fresh green light, blossom in the air, misty mornings |
| June to August | bright and golden, drifting specks by day, fireflies at night, trembling air in a heat wave |
| September | honey-coloured light, morning mist: harvest |
| October and November | orange light, falling vine leaves, more mist |

## Calendar

`ReadRules` in `WYSky.cpp` is the only place that reads the calendar and the weather of the rules. The state of the ground
(wet, snow, rime, drought) changes per spell of weather, which lasts `WeatherDays`.

## Pictures

`wy.Sky <weather> <hour>` in the console, or `-WYWeather=` and `-WYHour=` next to `-WYShots=`. Weather: 0 sunny, 1 cloudy,
2 rain, 3 storm, 4 frost, 5 heat, 6 snow; -1 follows the rules.

## Cost

No volumetric clouds. Falling things are instances placed by their material, and each kind is off unless the weather needs
it. If the fog is too expensive: `r.VolumetricFog 0`.
