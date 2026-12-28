"""Writes Art/Characters/characters.json: which people, animals and clips there are. python3 index.py"""
import json
import os

import animal_clips
import animals
import clips
import crew


def table():
    def person(c):
        return dict(name=c["name"], scale=round(c["tall"] / 1.70, 3))
    human = {n: dict(seconds=round(c["seconds"], 3), loop=c["loop"], speed=c["speed"], tool=c["tool"]) for n, c in clips.CLIPS.items()}
    herd = {}
    for n, make in animals.HERD.items():
        a = make()
        herd[n] = {c: dict(seconds=round(len(animal_clips.bake(a, c)) / 30 - 1 / 30, 3), loop=c != "Flap", speed=a.speeds.get(c, 0)) for c in a.clips}
    return dict(about="Speeds in metres per second at play rate 1. scale is the height compared to the average adult.",
                workers=[person(c) for c in crew.WORKERS], visitors=[person(c) for c in crew.VISITORS], clips=human, animals=herd)


if __name__ == "__main__":
    out = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "Characters", "characters.json"))
    with open(out, "w") as f:
        json.dump(table(), f, indent=1)
        f.write("\n")
