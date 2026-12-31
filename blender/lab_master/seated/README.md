# The seated start-up

1080 x 1920, 24 fps, 264 frames (11 s), with sound. The wearer sits in the laboratory's cockpit chair in the dark, lit by the monitors; the screens and the helmet's lamps strike, the chair rises, the hands type; then the screens and lamps die one after another, so the last frame runs into the first (it loops).
The laboratory file, the wearer, the helmet file, the pictures hidden in the screens and the recordings are not in this repository.

1. `LAB=file.blend pod.py` cuts the cockpit out of the laboratory into `pod.blend`.
2. `hud/turn.py` renders 24 poses of the helmet, `REFS=folder hud/paint.py` draws the monitors' pictures from them (`eggs.py`: what is hidden in them).
3. `render.sh "wide face rise type keys front"` renders the frames.
4. `sound.py`, then `ffmpeg -i mix_raw.wav -af loudnorm=I=-16:TP=-1.5:LRA=11 -ar 48000 mix.wav`.
5. `finish.py film.mp4` joins picture and sound and prints the jumps between neighbouring frames.

`pose.py`: sitting, reaching, typing. `rig.py`: the chair's mechanism about its real pins, cuts and cameras.

## Sound

No tone is generated: every sound is a recording that is cut, sped up or slowed down, filtered and placed on the frame where the thing happens. A motor's pitch follows the speed of the part it moves.

* keys (press and release), relays, lamps: `bucklespring-data` 1.4.0 (Ubuntu), a real buckling spring keyboard, GPL-2+; its `wav` folder is expected as `snd/keys`
* servo motors, 3D printer, door: `sonic-pi-samples` 3.2.2 (Ubuntu), CC0: `mehackit_robot1`, `3`, `5`, `loop_3d_printer`, `perc_door`, converted to 48 kHz WAV in `snd/`
