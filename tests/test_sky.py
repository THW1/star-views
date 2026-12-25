#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check camera, star lookup and the picture itself.
# Decisions:   The reference angles come from astropy (precession, nutation, aberration, no refraction). Stored
#              as numbers, so the test does not need astropy; hence the tolerance of 0.5 deg.
# Constraints: Needs PySide6, numpy, Pillow and an OpenGL driver:
#              LIBGL_ALWAYS_SOFTWARE=1 QSG_RHI_BACKEND=opengl xvfb-run -a python3 tests/test_sky.py
#              Run it with QT_SCALE_FACTOR=1.5 as well: scaled displays must show the same picture.
# === END CONTEXT ===
import datetime as dt, pathlib, re, sys, time
import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine
from PySide6.QtQuick import QQuickView

root = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(root/"tools"))
from make_skies import N, octahedral
app = QGuiApplication([])
js = QJSEngine()
sky = js.importModule(str(root/"package/contents/code/sky.mjs"))
ms = lambda t: dt.datetime.fromisoformat(t + "+00:00").timestamp()*1000
vec = lambda ra, dec: np.array([np.cos(np.radians(dec))*np.cos(np.radians(ra)), np.cos(np.radians(dec))*np.sin(np.radians(ra)), np.sin(np.radians(dec))])
STARS = {"Sirius": vec(101.28716, -16.71612), "Vega": vec(279.23473, 38.78369), "Polaris": vec(37.95456, 89.26411)}
 
REFERENCE = [("Sirius", "2026-12-25T22:00", 153.01, 15.53),
             ("Sirius", "2026-06-21T01:30", 30.65, -49.58),
             ("Vega", "2026-12-25T22:00", 340.67, 5.28),
             ("Vega", "2026-06-21T01:30", 233.99, 68.55),
             ("Polaris", "2026-12-25T22:00", 359.51, 54.55),
             ("Polaris", "2026-06-21T01:30", 1.03, 53.84)]


def camera(ms, latitude, longitude, direction, sun=None):
    c = (sky.property("cameraAt").call([ms, longitude, js.toScriptValue(sun.tolist())]) if direction == 4
         else sky.property("camera").call([ms, latitude, longitude, direction])).toVariant()
    return {k: np.array(c[k]) for k in ("right", "up", "fwd")}


# Azimuth and altitude at 54 N 10 E
for name, t, az, alt in REFERENCE:
    c = camera(ms(t), 54, 10, 0)                                # looking north, 32 deg up
    a = np.radians(32)
    up, north = c["up"]*np.cos(a) + c["fwd"]*np.sin(a), c["fwd"]*np.cos(a) - c["up"]*np.sin(a)
    v = np.radians(az), np.radians(alt)
    expected = np.cos(v[1])*(np.cos(v[0])*north + np.sin(v[0])*c["right"]) + np.sin(v[1])*up
    error = np.degrees(np.arccos(STARS[name] @ expected))
    print(f"{name} {t}: off by {error:.2f} deg")
    assert error < 0.5
    got = sky.property("altAz").call([ms(t), 54, 10, js.toScriptValue(STARS[name].tolist())]).toVariant()
    assert abs(got[0] - alt) < 0.5 and abs((got[1] - az + 180) % 360 - 180)*np.cos(v[1]) < 0.5

# "At our Sun": a proper camera, and the sky turns counterclockwise by 90 deg in a quarter of a sidereal day
def angle(c, v): return np.degrees(np.arctan2(c["up"] @ v, c["right"] @ v))
for target in (vec(39.9, 60.8), vec(99.2, -38.8)):
    a, b = camera(ms("2026-12-25T12:00"), 54, 10, 4, target), camera(ms("2026-12-25T12:00") + 86164091/4, 54, 10, 4, target)
    for c in (a, b):
        assert np.allclose([c["right"] @ c["up"], c["right"] @ target, c["up"] @ target], 0) and np.allclose(np.cross(c["right"], target), c["up"])
    turn = (angle(b, STARS["Sirius"]) - angle(a, STARS["Sirius"])) % 360
    print(f"at our Sun: a quarter day turns the sky by {turn:.2f} deg")
    assert abs(turn - 90) < 0.01

# Pixels within REACH of a star must find the star's cell with one of their 25 lookups; "fade" is the shader's
# weight of a dot towards its edge, so a small value means that only an invisible rim is lost
shader = (root/"shaders-src/sky.frag").read_text()
STEP = float(re.search(r"float STEP = ([\d.]+)", shader)[1])
REACH = float(re.search(r"float REACH = ([\d.]+)\*STEP", shader)[1])*STEP
rng = np.random.default_rng(1)
star = rng.normal(size=(400000, 3)); star /= np.linalg.norm(star, axis=1, keepdims=True)
star[:100000] *= [1, 1, 1e-2]; star[100000:200000] *= [1, 1e-2, 1]      # crowd the folds of the map
star /= np.linalg.norm(star, axis=1, keepdims=True)
e1 = np.cross(star, rng.normal(size=star.shape)); e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
e2 = np.cross(star, e1)
r = REACH*np.sqrt(rng.random(len(star)))[:, None]; phi = rng.random(len(star))[:, None]*2*np.pi
pixel = star + r*(np.cos(phi)*e1 + np.sin(phi)*e2)
cell = lambda v: np.minimum((octahedral(v)*N).astype(int), N - 1)
found = np.zeros(len(star), bool)
for i in range(-2, 3):
    for j in range(-2, 3):
        found |= (cell(pixel + STEP*(i*e1 + j*e2)) == cell(star)).all(axis=1)
lost = ((1 - (r[~found, 0]/REACH)**2)**2).max(initial=0)
print(f"lookups that miss their star: {np.mean(~found):.4%}, largest fade lost {lost:.2f}")
assert lost < 0.2

# The picture: bright dots exactly where the geometry puts them
def shot(system, direction, t, latitude, **settings):
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1280, 720)
    v.setInitialProperties({"system": system, "direction": direction, "fixedTime": ms(t), "latitude": latitude, "longitude": 10, "markSun": False, **settings})
    v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); v.show()
    end = time.time() + 30
    while not v.rootObject().property("ready"):
        assert time.time() < end, f"no sky image for {system}"
        app.processEvents()
    img = v.grabWindow().convertToFormat(QImage.Format_RGBA8888)
    v.close()
    return np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[..., :3].max(axis=2)

systems = js.importModule(str(root/"package/contents/code/systems.mjs")).property("SYSTEMS").toVariant()
sun_from = {s["id"]: -np.array(s["pos"])/np.linalg.norm(s["pos"]) for s in systems if s["id"] != "sun"}
for system, target, direction, t, latitude in [("sun", STARS["Sirius"], 2, "2026-12-25T22:00", 54), ("alpha-centauri", sun_from["alpha-centauri"], 0, "2026-12-26T02:00", 54),
                                               ("arcturus", sun_from["arcturus"], 2, "2026-12-25T20:00", 54), ("vega", sun_from["vega"], 2, "2026-12-26T00:00", 30),
                                               ("vega", sun_from["vega"], 4, "2026-12-25T11:00", 54), ("arcturus", sun_from["arcturus"], 4, "2026-12-25T11:00", 54)]:
    img = shot(system, direction, t, latitude); h, w = img.shape
    c = camera(ms(t), latitude, 10, direction, target)
    z = c["fwd"] @ target; tan = np.tan(np.radians(30))
    x, y = w/2 + (c["right"] @ target)/z/tan*h/2, h/2 - (c["up"] @ target)/z/tan*h/2
    k = 4; box = img[round(y) - k:round(y) + k + 1, round(x) - k:round(x) + k + 1]
    py, px = np.argwhere(box == box.max()).mean(axis=0)          # middle of the brightest pixels
    off = np.hypot(px + round(x) - k + 0.5 - x, py + round(y) - k + 0.5 - y)
    print(f"from {system}, {w}x{h}: dot of brightness {box.max()} at {off:.1f} px from ({x:.0f}, {y:.0f})")
    assert box.max() > 90 and off < 1.5

# The tour visits every system once, in order, and shows the same sky as the setting for that system
table = js.importModule(str(root/"package/contents/code/systems.mjs")).property("SYSTEMS")
stops = [sky.property("tourStop").call([table, 30, ms("2026-12-25T00:10") + i*1800000]).property("id").toString() for i in range(len(systems))]
assert sorted(stops) == sorted(s["id"] for s in systems) and stops.index("sirius") == (stops.index("barnards-star") + 1) % len(stops)
assert all((root/f"package/contents/images/{i}.png").exists() for i in stops)
now = sky.property("tourStop").call([table, 60, ms("2026-12-25T22:00")]).property("id").toString()
a, b = shot(now, 2, "2026-12-25T22:00", 54), shot("tour", 2, "2026-12-25T22:00", 54)
print(f"tour of {len(stops)} systems; at 22:00 it shows {now}, {np.count_nonzero(a != b)} pixels differ (its name)")
assert 0 < np.count_nonzero(a != b) < 5000 and not (a != b)[:a.shape[0]*3//4].any()
# Own direction: the centre is where the settings say; the compass points are special cases of it
for az, height in ((180, 32), (45, 63), (300, 90)):
    c = sky.property("view").call([ms("2026-12-25T22:00"), 54, 10, 5, az, height])
    got = sky.property("altAz").call([ms("2026-12-25T22:00"), 54, 10, c.property("fwd")]).toVariant()
    assert abs(got[0] - height) < 1e-4 and (height == 90 or abs(got[1] - az) < 1e-6), got
assert np.array_equal(shot("sun", 5, "2026-12-25T22:00", 54, azimuth=90), shot("sun", 1, "2026-12-25T22:00", 54))

# Time: local time as text, and the same picture whether the clock says so, is shifted there or stands still there
parse = lambda text: sky.property("parseTime").call([text]).toNumber()
for text in ("2026-06-21 00:00", "2026-12-24T7:05", " 1066-10-14 09:00 "):
    y, mo, d, h, mi = map(int, re.findall(r"\d+", text))
    if y > 1970: assert parse(text) == dt.datetime(y, mo, d, h, mi).timestamp()*1000, text
    assert not np.isnan(parse(text)), text
for text in ("", "tomorrow", "2026-02-30 12:00", "2026-13-01 12:00", "2026-01-01 24:00", "2026-01-01 12:60", "2026-01-01"): assert np.isnan(parse(text)), text
june = dt.datetime.fromtimestamp(ms("2026-06-20T22:00")/1000)
there = shot("alpha-centauri", 2, "2026-06-20T22:00", 54)
assert np.array_equal(there, shot("alpha-centauri", 2, "2026-06-18T19:00", 54, timeMode=1, shiftDays=2, shiftHours=3))
assert np.array_equal(there, shot("alpha-centauri", 2, "2026-12-25T10:00", 54, timeMode=2, stillAt=f"{june:%Y-%m-%d %H:%M}"))
assert np.array_equal(shot("vega", 2, "2026-12-25T10:00", 54), shot("vega", 2, "2026-12-25T10:00", 54, timeMode=2, stillAt="nonsense"))
# Tour and time-lapse keep to the real clock
v = QQuickView(); v.setInitialProperties({"system": "tour", "fixedTime": ms("2026-12-25T22:00"), "timeMode": 2, "stillAt": "2026-06-21 00:00", "lapse": True})
v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); o = v.rootObject()
assert o.property("wanted").property("id").toString() == now and o.property("epoch").property("years").toNumber() == \
    sky.property("lapse").call([ms("2026-12-25T22:00"), -dt.datetime.fromtimestamp(ms("2026-12-25T22:00")/1000).astimezone().utcoffset().total_seconds()/60, 24, 50000]).property("years").toNumber()
v.close()
# Regression: a change of system in the moment of creation, with the cover still closed, left the picture black
v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(640, 360)
v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); v.show()
v.rootObject().setProperty("system", "vega")
end = time.time() + 10
while not v.rootObject().property("ready"):
    assert time.time() < end, "black after a change of system at the start"
    app.processEvents()
v.close()
print("all passed")
