#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Write the constellation figures with the places of their stars in space.
# Decisions:   Places instead of directions, so that one file serves every system: code/figures.mjs works out how
#              a figure looks from there.
# Constraints: Input is skycultures/<id>/index.json of Stellarium 24 or later (stars as Hipparcos numbers).
# Invariants:  Light-years from the Sun, equatorial J2000, as "pos" and "vel" in code/systems.mjs.
# Related:     called by make_skies.sh; uses load() of make_skies.py; writes code/constellations.mjs
# Tests:       tests/test_figures.py
# === END CONTEXT ===
import json, pathlib, sys
import numpy as np
from make_skies import KMS, LY, load

cat = load(sys.argv[1])
hip, vel = cat.hip, np.nan_to_num(cat.vel)*KMS
index, points, figures, missing = {}, [], [], []
for c in json.loads(pathlib.Path(sys.argv[2]).read_text(encoding="utf-8"))["constellations"]:
    lines = []
    for chain in c["lines"]:
        chain = [h for h in chain if isinstance(h, int)]                # may start with a line style
        missing += [h for h in chain if h not in hip]
        for h in chain:
            if h in hip and h not in index:
                index[h] = len(points)
                points.append([round(float(v)*LY, 2) for v in cat.pos[hip[h]]] + [round(float(v), 4) for v in vel[hip[h]]])
        lines.append([index[h] for h in chain if h in hip])
    figures.append([c["common_name"].get("native") or c["common_name"]["english"], lines])
text = lambda v: json.dumps(json.dumps(v, separators=(",", ":"), ensure_ascii=False), ensure_ascii=False)
(pathlib.Path(sys.argv[3])/"code/constellations.mjs").write_text(
    "// Written by tools/make_constellations.py. POINTS: place (light-years), velocity\n// (light-years per 1000 years); FIGURES: name, chains of points\n"
    f"export const POINTS = JSON.parse({text(points)});\nexport const FIGURES = JSON.parse({text(figures)});\n", encoding="utf-8")
print(f"constellations: {len(figures)} figures, {len(points)} stars, not in the catalogue: {sorted(set(missing)) or 'none'}")
