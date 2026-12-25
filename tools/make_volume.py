#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Write the stars around the Sun as a list for the star map.
# Decisions:   AT-HYG instead of the fuller Gaia catalogue of nearby stars: within 100 light-years it only lacks
#              faint red dwarfs, and it may be shipped with the plugin, so that no download is needed.
#              Stars closer together than 0.5 light-years become one: at the map's scale they would share a pixel.
# Invariants:  Coordinates: light-years from the Sun, galactic (x to the centre, z to the north pole of the galaxy).
#              Sorted by luminosity, brightest first; code/volume.mjs relies on that to pick the brightest.
#              The list is a string of JSON: as a JavaScript literal it would have to go through the QML compiler.
# Limitations: The faint dwarfs that are missing further out make the middle of the map look denser than it is.
# Related:     called by make_skies.sh; uses load() of make_skies.py; writes code/stars.mjs
# Tests:       tests/test_volume.py
# === END CONTEXT ===
import json, pathlib, re, sys
import numpy as np
from make_skies import LY, load

COUNT = 4000                                    # stars drawn at most, also in code/volume.mjs
GALACTIC = np.array([[-0.0548756, -0.8734371, -0.4838350], [0.4941094, -0.4448296, 0.7469822], [-0.8676661, -0.1980764, 0.4559838]])
NAMES = {"Sol": "Sun", "Rigil Kentaurus": "Alpha Centauri", "Ran": "Epsilon Eridani",       # better known names
         "Gl 71": "Tau Ceti", "Gl 820A": "61 Cygni"}


def merge(pos, absmag, ci, names):
    """Join neighbours; the brightest gives place and colour, the first name in order of brightness is kept."""
    order, free, out = np.argsort(absmag, kind="stable"), np.ones(len(pos), bool), []
    for i in order:
        if not free[i]: continue
        group = [j for j in np.flatnonzero(free & (np.abs(pos - pos[i]).max(axis=1) < 0.5)) if np.linalg.norm(pos[j] - pos[i]) < 0.5]
        free[group] = False
        group.sort(key=lambda j: absmag[j])
        light = -2.5*np.log10(np.sum(10**(-0.4*absmag[group])))
        out.append((pos[i], light, ci[i], next((names[j] for j in group if names[j]), "")))
    return sorted(out, key=lambda s: s[1])


if __name__ == "__main__":
    pos, absmag, ci, hosts, _ = load(sys.argv[1])
    name_at = {tuple(p): n for n, p in hosts.items()}
    near = np.flatnonzero(np.linalg.norm(pos, axis=1)*LY <= 200)
    names = [NAMES.get(n, "" if re.match(r"(Gl|GJ|NN|Wo) ", n) else n) for n in (name_at.get(tuple(pos[i]), "") for i in near)]
    stars = merge(pos[near] @ GALACTIC.T * LY, absmag[near], ci[near], names)
    keep = [s for i, s in enumerate(stars) if i < COUNT or np.linalg.norm(s[0]) <= 100]
    rows = [[*(round(float(c), 1) for c in p), round(float(m), 1), round(float(b), 1)] + ([n] if n else []) for p, m, b, n in keep]
    out = pathlib.Path(sys.argv[2])/"code/stars.mjs"
    out.write_text("// Written by tools/make_volume.py: x, y, z (light-years, galactic), absolute magnitude, colour index B-V, name\n"
                   f"export const STARS = JSON.parse({json.dumps(json.dumps(rows, separators=(',', ':'), ensure_ascii=False), ensure_ascii=False)});\n", encoding="utf-8")
    print(f"map: {len(rows)} stars and systems, {sum(np.linalg.norm(r[:3]) <= 100 for r in rows)} within 100 light-years")
