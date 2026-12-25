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
from types import SimpleNamespace
import numpy as np
from PIL import Image

SYSTEMS = [("sun", "Sun", "Sol"), ("alpha-centauri", "Alpha Centauri", "Rigil Kentaurus"),   # id, name, catalogue name
           ("barnards-star", "Barnard's Star", "Barnard's Star"), ("sirius", "Sirius", "Sirius"),   # nearest first, also in the tour
           ("epsilon-eridani", "Epsilon Eridani", "Ran"), ("61-cygni", "61 Cygni", "Gl 820A"), ("procyon", "Procyon", "Procyon"),
           ("tau-ceti", "Tau Ceti", "Gl 71"), ("altair", "Altair", "Altair"), ("vega", "Vega", "Vega"),
           ("fomalhaut", "Fomalhaut", "Fomalhaut"), ("pollux", "Pollux", "Pollux"), ("arcturus", "Arcturus", "Arcturus"),
           ("capella", "Capella", "Capella")]
N, LIMIT, LY = 512, 6.5, 3.26156        # cells per side, faintest magnitude, light-years per parsec
KMS = 1000/299792.458                   # km/s in light-years per 1000 years


def load(path):
    """The catalogue: pos (parsec, equatorial J2000), vel (km/s, nan = unknown), absmag, ci; row by name and by Hipparcos number."""
    pos, vel, absmag, ci, row, hip = [], [], [], [], {}, {}
    for r in csv.DictReader(gzip.open(path, "rt", encoding="utf-8")):
        if not r["mag"]: continue
        mag, dist = float(r["mag"]), float(r["dist"] or 1e5)
        known = dist < 99999
        if not known:
            if mag > LIMIT: continue
            dist = 1000/LY
        ra, dec = np.radians(float(r["ra"])*15), np.radians(float(r["dec"]))
        if r["proper"] or r["gl"]: row[r["proper"] or r["gl"]] = len(pos)     # name, else number in the Gliese catalogue
        if r["hip"]: hip[int(r["hip"])] = len(pos)
        pos.append(dist*np.array([np.cos(dec)*np.cos(ra), np.cos(dec)*np.sin(ra), np.sin(dec)]))
        vel.append([float(r[k] or "nan") if known else np.nan for k in ("vx", "vy", "vz")])
        absmag.append(float(r["absmag"]) if r["proper"] == "Sol" else mag - 5*np.log10(dist/10))
        ci.append(float(r["ci"] or 0.6))
    vel = np.array(vel)
    vel[row["Sol"]] = 0                                         # all velocities are relative to the Sun
    return SimpleNamespace(pos=np.array(pos), vel=vel, absmag=np.array(absmag), ci=np.array(ci), row=row, hip=hip)


def temperature(ci):
    """Of a star's surface, from its colour B-V (Ballesteros 2012); about 5 % off, red dwarfs up to 15 % too hot."""
    return 4600*(1/(0.92*ci + 1.7) + 1/(0.92*ci + 0.62))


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
    cat = load(sys.argv[1])
    table = []
    for sid, name, star in SYSTEMS:
        i = cat.row[star]
        dirs, mag, keep = sky(cat.pos, cat.absmag, cat.pos[i])
        img = texture(dirs, mag, cat.ci[keep])
        Image.fromarray(img).save(out/f"images/{sid}.png")
        place = cat.pos[i]*LY if star != "Sol" else np.zeros(3)
        entry = {"id": sid, "name": name if star == "Sol" else f"{name} ({np.linalg.norm(place):.0f} light-years)",
                 "pos": [round(x, 3) for x in place.tolist()], "vel": [round(x, 5) for x in (cat.vel[i]*KMS).tolist()], "kelvin": round(temperature(cat.ci[i]))}
        table.append(entry)
        print(f"{name}: {len(mag)} stars, {np.count_nonzero(img[:N, :, 2])} dots, brightest {mag.min():.1f}")
    (out/"code/systems.mjs").write_text("// Written by tools/make_skies.py. In the star frame: pos = place in light-years,\n"
        "// vel = velocity in light-years per 1000 years, both relative to the Sun in the year 2000; kelvin = temperature.\n"
        "export const SYSTEMS = [\n" + "".join(f"    {json.dumps(e)},\n" for e in table) + "];\n")
