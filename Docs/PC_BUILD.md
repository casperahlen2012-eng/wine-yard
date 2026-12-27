# Building and photographing the game on the PC

Work only inside the clone, install nothing, never force-push.

1. `git fetch`, check out `claude/project-thread-648ch7`, pull. Local changes that would be lost: stop and report them.
2. Run `Tools\setup.bat` with its output in a log under `Saved\`.
3. Small compile errors (a wrong API name, a missing include): fix, commit and push on the same branch, go on. Larger ones:
   report file, line and error text.
4. Take pictures. The game closes itself afterwards.
   `UnrealEditor.exe WineYard.uproject /Game/Generated/Maps/Domaine -game -windowed -ResX=1600 -ResY=900 -WYShots=<clone>/Saved/shots`
   and once more with `-WYRich -WYDay=255` and another folder.
5. Put JPG copies, at most 1600 pixels wide, in `Docs/shots/` and push them.
6. Report: which steps worked, log lines that matter (all that start with `WINEYARD`), and what looks wrong in the pictures.
