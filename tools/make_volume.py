#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Write the stars around the Sun as a list for the star map.
# Decisions:   AT-HYG instead of the fuller Gaia catalogue of nearby stars: within 100 light-years it only lacks
#              faint red dwarfs, and it may be shipped with the plugin, so that no download is needed.
#              Stars closer together than 0.5 light-years become one: at the map's scale they would share a pixel.
# Invariants:  Coordinates: light-years from the Sun, galactic (x to the centre, z to the north pole of the galaxy).
#              Sorted by luminosity, brightest first; code/volume.mjs relies on that to pick the brightest.
#              Holds every star that is on a map at some time within SPAN, so also some that are outside today.
#              Merged stars move as one, with the velocity of the brightest.
#              The list is a string of JSON: as a JavaScript literal it would have to go through the QML compiler.
# Limitations: The faint dwarfs that are missing further out make the middle of the map look denser than it is.
#              For the same reason the time-lapse loses faint stars: those that leave are known, those that arrive are not.
# Related:     called by make_skies.sh; uses load() of make_skies.py; writes code/stars.mjs
# Tests:       tests/test_volume.py
# === END CONTEXT ===
import json, pathlib, re, sys
import numpy as np
from make_skies import KMS, LY, load

SPAN = 100                                      # thousand years to either side, as in make_motion.py
COUNT = 4000                                    # stars drawn at most, also in code/volume.mjs
GALACTIC = np.array([[-0.0548756, -0.8734371, -0.4838350], [0.4941094, -0.4448296, 0.7469822], [-0.8676661, -0.1980764, 0.4559838]])
NAMES = {"Sol": "Sun", "Rigil Kentaurus": "Alpha Centauri", "Ran": "Epsilon Eridani",       # better known names
         "Gl 71": "Tau Ceti", "Gl 820A": "61 Cygni"}


def merge(pos, vel, absmag, ci, names):
    """Join neighbours; the brightest gives place, velocity and colour, the first name in order of brightness is kept."""
    order, free, out = np.argsort(absmag, kind="stable"), np.ones(len(pos), bool), []
    for i in order:
        if not free[i]: continue
        group = [j for j in np.flatnonzero(free & (np.abs(pos - pos[i]).max(axis=1) < 0.5)) if np.linalg.norm(pos[j] - pos[i]) < 0.5]
        free[group] = False
        group.sort(key=lambda j: absmag[j])
        light = -2.5*np.log10(np.sum(10**(-0.4*absmag[group])))
        out.append((pos[i], light, ci[i], next((names[j] for j in group if names[j]), ""), vel[i]))
    return sorted(out, key=lambda s: s[1])


if __name__ == "__main__":
    cat = load(sys.argv[1])
    name_at = {i: n for n, i in cat.row.items()}
    pos, vel = cat.pos @ GALACTIC.T * LY, np.nan_to_num(cat.vel) @ GALACTIC.T * KMS        # unknown: stands still
    distance = lambda t: np.linalg.norm(pos + vel*t, axis=1)
    times = range(-SPAN, SPAN + 1, 5)
    near = np.flatnonzero(np.min([distance(t) for t in times], axis=0) <= 200)
    names = [NAMES.get(n, "" if re.match(r"(Gl|GJ|NN|Wo) ", n) else n) for n in (name_at.get(i, "") for i in near)]
    stars = merge(pos[near], vel[near], cat.absmag[near], cat.ci[near], names)
    pos, vel = np.array([s[0] for s in stars]), np.array([s[4] for s in stars])
    keep = np.zeros(len(stars), bool)
    for t in times:
        r = distance(t)
        keep |= r <= 100
        keep[np.flatnonzero(r <= 200)[:COUNT]] = True
    rows = [[*(round(float(c), 1) for c in p), round(float(m), 1), round(float(b), 1), n, *(round(float(c), 3) for c in v)]
            for (p, m, b, n, v), k in zip(stars, keep) if k]
    out = pathlib.Path(sys.argv[2])/"code/stars.mjs"
    out.write_text("// Written by tools/make_volume.py: x, y, z (light-years, galactic), absolute magnitude, colour index B-V, name,\n"
                   "// velocity (light-years per 1000 years)\n"
                   f"export const STARS = JSON.parse({json.dumps(json.dumps(rows, separators=(',', ':'), ensure_ascii=False), ensure_ascii=False)});\n", encoding="utf-8")
    print(f"map: {len(rows)} stars and systems, {sum(np.linalg.norm(r[:3]) <= 100 for r in rows)} within 100 light-years")
