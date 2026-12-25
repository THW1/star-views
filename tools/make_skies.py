#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Compute the naked-eye sky of each system and store it as a data texture for the shader.
# Decisions:   One finished image per system, built ahead. Computing it in the plugin takes only 5 ms, but
#              the result cannot be handed to the shader reliably: Plasma's lock screen filters network
#              requests, which "data:" images may count as, and a Canvas is resampled on scaled displays.
#              Stars that share a cell are drawn as one, with their light added up.
#              Stars within 0.1 light-years of the host are left out: they are its own close companions, as
#              bright as a second sun, and the sky is meant to stay dark.
# Invariants:  N, cell layout and magnitude scale must match shaders-src/sky.frag. Image: upper half = offset
#              in the cell (R, G) and magnitude (B, 0 = empty), lower half = colour index (R).
# Limitations: Brightness follows distance only; the change in dimming by dust is ignored.
#              Companions further out than that stay, but their brightness is uncertain: it hangs on the
#              difference of two measured distances (Capella has such a one).
#              The few bright stars without a known distance are put at 1000 light-years.
# Related:     called by make_skies.sh; writes images/<id>.png and code/systems.mjs
# Tests:       tests/test_sky.py
# === END CONTEXT ===
import csv, gzip, json, pathlib, sys
import numpy as np
from PIL import Image

SYSTEMS = [("sun", "Sun", "Sol"), ("alpha-centauri", "Alpha Centauri", "Rigil Kentaurus"),   # id, name, catalogue name
           ("barnards-star", "Barnard's Star", "Barnard's Star"), ("sirius", "Sirius", "Sirius"),   # nearest first, also in the tour
           ("epsilon-eridani", "Epsilon Eridani", "Ran"), ("61-cygni", "61 Cygni", "Gl 820A"), ("procyon", "Procyon", "Procyon"),
           ("tau-ceti", "Tau Ceti", "Gl 71"), ("altair", "Altair", "Altair"), ("vega", "Vega", "Vega"),
           ("fomalhaut", "Fomalhaut", "Fomalhaut"), ("pollux", "Pollux", "Pollux"), ("arcturus", "Arcturus", "Arcturus"),
           ("capella", "Capella", "Capella")]
N, LIMIT, LY = 512, 6.5, 3.26156        # cells per side, faintest magnitude, light-years per parsec


def load(path):
    """Positions (parsec, equatorial J2000), absolute magnitude, colour index, positions by name and by Hipparcos number."""
    pos, absmag, ci, hosts, hip = [], [], [], {}, {}
    for r in csv.DictReader(gzip.open(path, "rt", encoding="utf-8")):
        if not r["mag"]: continue
        mag, dist = float(r["mag"]), float(r["dist"] or 1e5)
        if dist >= 99999:                                       # distance unknown
            if mag > LIMIT: continue
            dist = 1000/LY
        ra, dec = np.radians(float(r["ra"])*15), np.radians(float(r["dec"]))
        p = dist*np.array([np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)])
        if r["proper"] == "Sol": absmag.append(float(r["absmag"]))
        else: absmag.append(mag - 5*np.log10(dist/10))
        pos.append(p); ci.append(float(r["ci"] or 0.6))
        if r["proper"] or r["gl"]: hosts[r["proper"] or r["gl"]] = p         # name, else number in the Gliese catalogue
        if r["hip"]: hip[int(r["hip"])] = p
    return np.array(pos), np.array(absmag), np.array(ci), hosts, hip


def sky(pos, absmag, host):
    """Directions and magnitudes of the visible stars; the third value picks them from the catalogue."""
    d = pos - host
    r = np.linalg.norm(d, axis=1)
    far = np.flatnonzero(r > 0.1/LY)
    mag = absmag[far] + 5*np.log10(r[far]/10)
    keep = far[mag <= LIMIT]
    return d[keep]/r[keep, None], mag[mag <= LIMIT], keep


def octahedral(v):
    """Directions to map coordinates 0..1, as cell() in sky.frag."""
    v = v/np.abs(v).sum(axis=1, keepdims=True)
    p = v[:, :2]
    folded = (1 - np.abs(p[:, ::-1]))*np.where(p < 0, -1, 1)
    return np.where(v[:, 2:] < 0, folded, p)*0.5 + 0.5


def texture(dirs, mag, ci):
    uv = octahedral(dirs)*N
    cell = np.minimum(uv.astype(int), N - 1)
    img = np.zeros((2*N, N, 3), np.uint8)
    light = np.zeros((N, N))
    np.add.at(light, (cell[:, 1], cell[:, 0]), 10**(-0.4*mag))
    for i in np.argsort(-mag):                                  # brightest last: it sets place and colour
        x, y = cell[i]
        level = (LIMIT + 2.5*np.log10(light[y, x]))/11
        img[y, x] = [*np.round((uv[i] - cell[i])*255), round(min(max(level*255, 1), 255))]
        img[N + y, x, 0] = round(min(max((ci[i] + 0.4)/2.4, 0), 1)*255)
    return img


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[2])
    pos, absmag, ci, hosts, _ = load(sys.argv[1])
    table = []
    for sid, name, star in SYSTEMS:
        dirs, mag, keep = sky(pos, absmag, hosts[star])
        img = texture(dirs, mag, ci[keep])
        Image.fromarray(img).save(out/f"images/{sid}.png")
        dist = np.linalg.norm(hosts[star])*LY
        entry = {"id": sid, "name": name if star == "Sol" else f"{name} ({dist:.0f} light-years)",
                 "pos": [round(x, 3) for x in (hosts[star]*LY).tolist()]}
        if star != "Sol": entry["sun"] = [round(x, 6) for x in (-hosts[star]*LY/dist).tolist()]
        table.append(entry)
        print(f"{name}: {len(mag)} stars, {np.count_nonzero(img[:N, :, 2])} dots, brightest {mag.min():.1f}")
    (out/"code/systems.mjs").write_text("// Written by tools/make_skies.py. pos = place in light-years, sun = direction of\n"
        "// our Sun, both in the star frame.\n"
        "export const SYSTEMS = [\n" + "".join(f"    {json.dumps(e)},\n" for e in table) + "];\n")
