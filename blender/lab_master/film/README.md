# The vertical film of the helmet in the laboratory

1080 x 1920, 24 fps, 366 frames, loops. The laboratory file and the wearer are not in this repository.

1. `joints.py` writes `joints.json` (hands and camera per frame, for the sparks).
2. `lab.py pano off|on pano_off|pano_on` takes the light of the place; `lab.py bg off bg/off_ FRAMES` renders key plates of the background.
3. `wearer.py fgy/ 58 7 FRAMES` renders the wearer; `wearer_hands.py` does the shot with the rubbing hands (204-287).
4. `comp.py film.mp4` puts them together: sparks, bloom, grade, H.264.

`shots.py` holds the cuts, cameras, the order in which the lamps strike and die, and the head's movement. `nod.py` moves head and mask cords, `rub.py` the hands.
Expected next to the scripts: `../lm/scene.blend` (the wearer) and, for `lab.py`, `LAB.blend`.
