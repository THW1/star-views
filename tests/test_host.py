#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check the host star: place, size, and what it does to the sky in its two forms.
# Decisions:   Reference heights and azimuths of the Sun at 54 N 10 E come from astropy, stored as numbers. Published
#              temperatures: K. Wik, University of Utah, table "nearest and brightest stars".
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
print("all passed")
