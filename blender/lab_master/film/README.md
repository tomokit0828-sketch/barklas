# The vertical film of the helmet in the laboratory

1080 x 1920, 24 fps, 252 frames (10.5 s), loops, silent. The laboratory file and the wearer are not in this repository.

A real scene filmed by a virtual camera: path-traced light, motion blur, lens glow. The room is rendered once per shot and stands behind the wearer as one blurred, glowing board, so it cannot crawl. The wearer is rendered at full size, frame by frame, lit only by the light of the room and the helmet's own lamps.

1. `plate.py WHAT 360 24` for `A`, `H`, `B`, `C`, and `plate.py pano 768 24`: the dark room as a picture and as light. `ON=1 plate.py H 360 24` and `ON=1 plate.py pano 768 24`: the same with the fluorescent tubes on, for the instant they strike.
2. `render.sh "H A G B C"` runs `person.py` for every shot; finished frames are skipped, so it can be stopped and started again.
3. `finish.py film.mp4` adds a very faint grain, writes H.264 and prints the jumps between neighbouring frames.

`shots.py`: cuts, cameras, the order in which the lamps strike and die, the head's movement. `nod.py`: head and mask cords. `wearmarks.py`: smears, scratches and fingerprints on the materials.
Expected next to this folder: `../lm/scene.blend` (the wearer). `plate.py` opens the laboratory file named in the environment variable `LAB`.
