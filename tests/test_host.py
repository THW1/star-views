#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check the host star and the second suns: place, size, and what they do to the sky.
# Decisions:   Reference heights and azimuths of the Sun at 54 N 10 E come from astropy, stored as numbers. Published
#              temperatures: K. Wik, University of Utah, table "nearest and brightest stars".
#              Second suns: Alpha Centauri B as measured in 2016 (Kervella et al., A&A 594, A107, table A.1), 61 Cygni B
#              from the catalogue's places for 2000, Sirius B's largest separation of 11.33" in 2023 (Wikipedia).
# Constraints: As tests/test_sky.py; run it with QT_SCALE_FACTOR=1.5 as well.
# === END CONTEXT ===
import datetime as dt, pathlib, time
import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine
from PySide6.QtQuick import QQuickView

root = pathlib.Path(__file__).parent.parent
app = QGuiApplication([])
js = QJSEngine()
sky = js.importModule(str(root/"package/contents/code/sky.mjs"))
systems = {s["id"]: s for s in js.importModule(str(root/"package/contents/code/systems.mjs")).property("SYSTEMS").toVariant()}
call = lambda name, *a: sky.property(name).call([js.toScriptValue(x) for x in a]).toVariant()
ms = lambda t: dt.datetime.fromisoformat(t + "+00:00").timestamp()*1000
REFERENCE = [("2026-12-25T11:20", 12.61, 179.99), ("2026-12-25T07:15", -3.53, 126.28), ("2026-06-21T11:20", 59.43, 179.18), ("2026-09-22T17:00", 1.95, 267.51), ("2040-03-10T09:00", 24.29, 138.17)]

for t, alt, az in REFERENCE:
    got = call("altAz", ms(t), 54, 10, call("sunlight", ms(t)))
    print(f"{t}: height {got[0]:.2f}, azimuth {got[1]:.2f}, astropy {alt}, {az}")
    assert abs(got[0] - alt) < 0.05 and abs(got[1] - az) < 0.08

for sid, kelvin in {"sun": 5800, "alpha-centauri": 5800, "vega": 9600, "fomalhaut": 8800, "procyon": 6700, "barnards-star": 3500, "epsilon-eridani": 5000, "61-cygni": 4600}.items():
    assert abs(systems[sid]["kelvin"]/kelvin - 1) < 0.07, sid
size = {k: np.degrees(2*call("discRadius", s["kelvin"])) for k, s in systems.items()}
print("diameters:", {k: round(float(v), 2) for k, v in size.items()})
assert abs(size["sun"] - 0.533) < 0.01 and min(size.values()) > 0.15 and max(size.values()) < 1.6
red, white, blue = (call("lightColour", t) for t in (3700, 5772, 10000))
assert red[0] > red[2]*2 and np.allclose(white, 1) and blue[2] > blue[0]*1.5
assert [call("darkness", a) for a in (20, -4, -16, -40)] == [0, 0, 1, 1]


def shot(t, **settings):
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1280, 720)
    v.setInitialProperties({"direction": 2, "latitude": 54, "longitude": 10, "fixedTime": ms(t), "markSun": False, "system": "arcturus", **settings})
    v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); v.show()
    end = time.time() + 0.8
    while time.time() < end: app.processEvents()
    o = v.rootObject(); assert o.property("ready")
    img = v.grabWindow().convertToFormat(QImage.Format_RGBA8888)
    cam, mode, light = o.property("cam").toVariant(), o.property("hostMode"), o.property("starlight"); v.close()
    return np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[..., :3].astype(int), cam, mode, light

noon, night = "2026-12-25T11:00", "2026-12-25T22:00"
plain, cam, *_ = shot(noon)
dark, *_ = shot(noon, hostStar=1)
day, *_, light = shot(noon, hostStar=2)
h, w = plain.shape[:2]
x, y = np.array(call("project", cam, call("sunlight", ms(noon)), w/h))*[w, h]
for name, img in (("dark sky", dark), ("daylight", day)):
    disc = np.argwhere(img.min(axis=2) >= (250 if name == "dark sky" else 249)) + 0.5
    near = disc[np.hypot(disc[:, 1] - x, disc[:, 0] - y) < 30]; cy, cx = near.mean(axis=0)
    across = 2*np.sqrt(len(near)/np.pi)*np.degrees(2*np.tan(np.pi/6)/h)
    print(f"{name}: disc at ({cx:.1f}, {cy:.1f}), expected ({x:.1f}, {y:.1f}), {across:.2f} deg wide")
    assert np.hypot(cx - x, cy - y) < 1.5 and 0.8*size["arcturus"] < across < 2.2*size["arcturus"]
far = np.hypot(*np.meshgrid(np.arange(w) - x, np.arange(h) - y)) > 0.4*h
points = lambda img: np.count_nonzero((np.abs(np.diff(img.sum(axis=2), axis=1)) > 60)[:, :][far[:, 1:]])
print(f"star edges at noon: without host star {points(plain)}, dark sky {points(dark)}, daylight {points(day)}; sky by day {day[h//3, w//4].tolist()}")
assert points(dark) > 0.95*points(plain) and points(day) == 0 and light == 0
r, g, b = day[h//3, w//4]; assert b > 100

# At night it changes nothing; looking at our Sun there is no daylight
for mode in (1, 2): assert np.abs(shot(night, hostStar=mode)[0] - shot(night)[0]).max() <= 4, mode
assert shot(noon, hostStar=2, direction=4)[2] == 1 and shot(noon, hostStar=2, direction=4)[3] == 1
# The Sun itself has no such view and looks south, with daylight
assert shot(noon, hostStar=2, direction=4, system="sun")[2] == 2

# Second suns. Seen from Earth they must be where they have been measured: position angle and separation in arcseconds
twins = js.importModule(str(root/"package/contents/code/twins.mjs")); assert not twins.isError(), twins.toString()
table = js.importModule(str(root/"package/contents/code/systems.mjs")).property("SYSTEMS")
system = {s["id"]: table.property(i) for i, s in enumerate(table.toVariant())}
year = lambda y: ((y - 2000)*365.25 + 10957.5)*86400000

def apparent(sid, y):
    b, a = np.array(twins.property("orbit").call([system[sid], year(y)]).toVariant()), np.array(systems[sid]["pos"])
    d = np.linalg.norm(a); s = a/d; east = np.cross([0, 0, 1], s); east /= np.linalg.norm(east)
    n, e = b @ np.cross(s, east), b @ east
    return np.degrees(np.arctan2(e, n)) % 360, np.hypot(n, e)/(d/3.26156)
for sid, y, pa, sep in (("alpha-centauri", 2016.1893, 305.19, 4.013), ("61-cygni", 2000, 149.7, 30.7), ("sirius", 2023, None, 11.33)):
    got = apparent(sid, y); print(f"{sid} B in {y}: {got[0]:.1f} deg, {got[1]:.2f} arcsec, measured {pa}, {sep}")
    assert (pa is None or abs(got[0] - pa) < 1) and abs(got[1]/sep - 1) < 0.01
pair = lambda sid, t: twins.property("pair").call([system[sid], ms(t)]).toVariant()
angle = lambda p: np.degrees(np.arccos(np.dot(p["host"], p["second"])))
apart = [angle(pair("capella", f"2026-{m:02d}-{d:02d}T12:00")) for m in range(1, 13) for d in (5, 15, 25)]
print(f"Capella: {min(apart):.1f} to {max(apart):.1f} deg apart"); assert max(apart) < 3.6 and max(apart) > 3
moons = {sid: pair(sid, noon)["light"]/10**(-0.4*(26.74 - 12.74)) for sid in ("alpha-centauri", "sirius", "61-cygni", "procyon")}
print("full Moons:", {k: round(float(v), 1) for k, v in moons.items()})
assert 150 < moons["alpha-centauri"] < 2100
assert all(abs(call("equalHeight", h, 1) - h) < 1e-6 for h in (-15, -3, 5, 50)) and -8 < call("equalHeight", 50, 1e-5) < -5

# In the picture, at midnight in June, when Alpha Centauri B stands in the south
june = "2026-06-20T22:00"; settings = dict(system="alpha-centauri", hostStar=1)
b, *_ = shot(june, **settings, secondStar=1); alone, cam, *_ = shot(june, **settings)
at = np.array(call("project", cam, pair("alpha-centauri", june)["second"], w/h))*[w, h]
gain = (b - alone).sum(axis=2); y, x = np.argwhere(gain > 0.9*gain.max()).mean(axis=0) + 0.5
print(f"Alpha Centauri B at ({x:.1f}, {y:.1f}), expected ({at[0]:.1f}, {at[1]:.1f})"); assert np.hypot(x - at[0], y - at[1]) < 1.5
far = np.hypot(*np.meshgrid(np.arange(w) - x, np.arange(h) - y)) > 0.4*h
assert points(b) > 0.95*points(alone)                                                      # the sky stays dark
glowing, *_, light = shot(june, **{**settings, "hostStar": 2}, secondStar=2)
unlit, *_, full = shot(june, **{**settings, "hostStar": 2}, secondStar=1)
print(f"starlight {light:.2f} with its light, {full:.2f} without; sky {glowing[h//3, w//4].tolist()}, {unlit[h//3, w//4].tolist()}")
assert light < 0.05 and points(glowing) == 0 and points(unlit) > 0.5*points(alone) and glowing[h//3, w//4].min() > 40
# Never without a host star, never in a system without a companion
assert np.array_equal(shot(june, system="alpha-centauri", secondStar=2)[0], shot(june, system="alpha-centauri")[0])
assert np.array_equal(shot(noon, hostStar=1, secondStar=2)[0], shot(noon, hostStar=1)[0])
print("all passed")
