#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Write the stars for the time-lapse of the night sky: places and velocities.
# Decisions:   One list for all systems, with every star that is visible to the naked eye from any of them at some
#              time within SPAN; the plugin works out the rest.
#              Members of a pair or group (closer than 1 light-year, speeds alike to 10 km/s) get one velocity, that
#              of the brightest. Their measured velocities differ by their orbits; as a straight line that would
#              drive them apart (Alpha Centauri's companions would drift through its sky as second suns).
# Invariants:  Light-years and light-years per 1000 years, equatorial J2000, as "pos" and "vel" in code/systems.mjs.
#              A string of JSON: as a JavaScript literal it would have to go through the QML compiler.
# Limitations: Without a measured velocity a star stands still; without a radial velocity it moves only sideways.
# Related:     called by make_skies.sh; uses load() of make_skies.py; writes code/moving.mjs
# Tests:       tests/test_motion.py
# === END CONTEXT ===
import json, pathlib, sys
import numpy as np
from make_skies import KMS, LIMIT, LY, SYSTEMS, load

SPAN = 100                                              # thousand years to either side
cat = load(sys.argv[1])
pos, vel = cat.pos*LY, np.nan_to_num(cat.vel)*KMS
absly = cat.absmag - 5*np.log10(10*LY)                  # magnitude at a distance of 1 light-year

hosts = [cat.row[star] for _, _, star in SYSTEMS]
keep = np.zeros(len(pos), bool)
for h in hosts:
    for t in range(-SPAN, SPAN + 1, 10):
        r = np.linalg.norm(pos - pos[h] + (vel - vel[h])*t, axis=1)
        keep |= absly + 5*np.log10(np.maximum(r, 0.01)) <= LIMIT
rows = np.flatnonzero(keep)
rows = rows[np.argsort(cat.absmag[rows], kind="stable")]        # most luminous first

p, v, grouped = pos[rows], vel[rows].copy(), 0
done = np.zeros(len(rows), bool)
for i in range(len(rows)):
    if done[i] or np.linalg.norm(p[i]) > 300: continue          # further out no distance is good to a light-year
    near = np.flatnonzero((np.abs(p - p[i]).max(axis=1) < 1) & ~done)
    group = [j for j in near if j != i and np.linalg.norm(p[j] - p[i]) < 1 and np.linalg.norm(v[j] - v[i]) < 10*KMS]
    v[group] = v[i]; done[group] = True; done[i] = True; grouped += len(group)
for (sid, _, _), h in zip(SYSTEMS, hosts):                      # systems.mjs has the velocity from the catalogue
    assert np.allclose(v[rows == h], vel[h]), f"{sid} is not the brightest of its group"

data = [[*(round(float(x), 2) for x in p[i]), *(round(float(x), 4) for x in v[i]), round(float(absly[r]), 2), round(float(cat.ci[r]), 1)]
        for i, r in enumerate(rows)]
(pathlib.Path(sys.argv[2])/"code/moving.mjs").write_text(
    "// Written by tools/make_motion.py: place (light-years), velocity (light-years per 1000 years), magnitude at a\n"
    "// distance of 1 light-year, colour index B-V\n"
    f"export const STARS = JSON.parse('{json.dumps(data, separators=(',', ':'))}');\n")
print(f"time-lapse: {len(rows)} stars, {grouped} companions tied to a brighter star, {np.isnan(cat.vel[rows, 0]).sum()} without a velocity")
