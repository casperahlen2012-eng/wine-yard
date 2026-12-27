"""Runs inside the Unreal editor (see Tools/setup.bat). Turns Art/Audio into sounds under /Game/Generated/Audio.

Only files that changed since the last run are imported again. Pass -WYClean to start over.
"""
import glob, hashlib, json, os
import unreal

ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
BASE = "/Game/Generated/Audio"
STAMP = os.path.join(ROOT, "Saved", "wineyard_audio.json")
VERSION = 1                                                       # raise it when the settings below change
LOOPS = ("amb_", "animal_bees", "winery_machine", "tractor_old_", "tractor_new_", "tractor_electric")

lib, tools = unreal.EditorAssetLibrary, unreal.AssetToolsHelpers.get_asset_tools()
problems = []

try:
    with open(STAMP) as f: stamps = json.load(f)
except (OSError, ValueError):
    stamps = {}
if "-WYClean" in unreal.SystemLibrary.get_command_line(): stamps = {}


def sound(file):
    name = os.path.splitext(os.path.basename(file))[0]
    path = f"{BASE}/{name}"
    with open(file, "rb") as f: key = f"{hashlib.md5(f.read()).hexdigest()} {VERSION}"
    if stamps.get(path) == key and lib.does_asset_exist(path): return False
    task = unreal.AssetImportTask()
    for k, v in dict(filename=file, destination_path=BASE, destination_name=name, automated=True, replace_existing=True, save=False).items():
        task.set_editor_property(k, v)
    tools.import_asset_tasks([task])
    wave = lib.load_asset(path)
    if not isinstance(wave, unreal.SoundWave):
        problems.append(f"{name} was not imported")
        return False
    wave.set_editor_property("looping", name.startswith(LOOPS))
    lib.save_loaded_asset(wave)
    stamps[path] = key
    return True


files = sorted(glob.glob(os.path.join(ROOT, "Art", "Audio", "*.ogg")) + glob.glob(os.path.join(ROOT, "Art", "Audio", "*.flac")))
done = 0
with unreal.ScopedSlowTask(len(files), "Sounds") as progress:
    for f in files:
        progress.enter_progress_frame(1, os.path.basename(f))
        done += sound(f)
os.makedirs(os.path.dirname(STAMP), exist_ok=True)
with open(STAMP, "w") as f: json.dump(stamps, f, indent=0)
unreal.log(f"WINEYARD AUDIO: {len(files)} sounds, {done} imported, {len(problems)} problems")
for p in problems: unreal.log_error("WINEYARD AUDIO: " + p)
