# Sound and music

`Audio/SoundModel` (plain C++, checked by `Tests/run_audio.sh`) decides what can be heard. `AWYAudio` plays it. The files are in
`Art/Audio`, `Tools/Unreal/audio_setup.py` imports them to `/Game/Generated/Audio`. Where they come from: `Art/Audio/SOURCES.md`.

## For other parts
Most sounds come by themselves, because `AWYAudio` watches the rules: ambience, weather, water, animals, strokes of work,
tractors, bees, placing and turning a tile, a click on a tile, ripe grapes, xp, a new level, a new season, upgrades of the house
and tractor, the door of the winery. For anything else, call:

    #include "Audio/WYAudio.h"
    AWYAudio::Cue(this, "winery_taste");                 // everywhere
    AWYAudio::Cue(this, "tractor_horn", &Place);         // from a place, in centimetres
    AWYAudio::Cue(this, "music_sting_medal");            // the music makes room for it

| Name | For |
|---|---|
| `music_sting_goal`, `music_sting_medal`, `music_sting_bad` | a quest is done, a prize, bad news |
| `winery_press`, `winery_bottle`, `winery_cork`, `winery_barrel`, `winery_taste` | things to click in the winery |
| `tractor_start`, `tractor_horn`, `animal_dog`, `animal_sheep`, `animal_chicken`, `animal_cow` | life on the estate |
| `ui_hover`, `ui_click`, `ui_back`, `ui_open`, `ui_buy`, `ui_sell`, `ui_refuse`, `ui_letter`, `ui_note` | the interface, through `AWYHud::OnCue` |

- Volumes come from `AWYHud::OnVolumes` and `AWYHud::Volumes`. Hour, night, rain and lightning come from `AWYSky`. While those
  classes are missing, `AWYAudio` uses its own values. **It finds them with `__has_include`: after merging the sky or the interface,
  rebuild `WYAudio.cpp`** (touch the file, or build clean).
- The ear hangs above the place the player looks at and not at the camera. `AWYAudio` owns the audio listener.

## Music
| When | Pieces |
|---|---|
| Start of the game | `mamie`, the theme |
| Spring, summer, autumn, winter | `jardin` and `printemps`; `ete` and `jardin`; `vendange` and `ete`; `hiver` and `souvenir`; and `mamie` in all of them |
| Night | `soir`, `souvenir` |
| In the winery | `cave`, `souvenir`; the piece outside waits and goes on afterwards |

Between two pieces it is quiet for 14 to 34 seconds.

## Making sounds
`python3 Art/Audio/make/music.py [piece]` and `python3 Art/Audio/make/effects.py [start of a name]`; needs are at the top of the files.
Loops and music are Ogg Vorbis, short sounds FLAC, all 48 kHz. `name_1`, `name_2`, ... are takes of one sound; the game never plays
the same take twice in a row. Every sound has its loudness (LUFS) in the script, so the balance is set there: music -20, ambience
-24 to -36, work -22 to -29, interface -23 to -38.
