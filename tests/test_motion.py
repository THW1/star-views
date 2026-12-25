#!/usr/bin/env python3
# === CONTEXT ===
# Purpose:     Check the time-lapse: velocities, clock, and that "today" shows the same sky as without it.
# Decisions:   Velocities are checked against published closest approaches to the Sun: Barnard's Star 3.75 light-years
#              around the year 11,800, Alpha Centauri (from Proxima) in about 26,700 years.
# Constraints: As tests/test_sky.py; run it with QT_SCALE_FACTOR=1.5 as well.
# === END CONTEXT ===
import datetime as dt, pathlib, time
import numpy as np
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication, QImage
from PySide6.QtQml import QJSEngine, QQmlComponent
from PySide6.QtQuick import QQuickView

root = pathlib.Path(__file__).parent.parent
app = QGuiApplication([])
js = QJSEngine()
load = lambda name: js.importModule(str(root/f"package/contents/code/{name}.mjs"))
sky, motion, figures, table = load("sky"), load("motion"), load("figures"), load("systems").property("SYSTEMS")
for m in (sky, motion, figures): assert not m.isError(), m.toString()
systems = {s["id"]: (i, s) for i, s in enumerate(table.toVariant())}
place = lambda sid, years: np.array(sky.property("place").call([table.property(systems[sid][0]), years]).toVariant())

# Closest approaches to the Sun
for sid, when, ly in (("barnards-star", 9800, 3.75), ("alpha-centauri", 27000, None)):
    years = np.arange(0, 60000, 100); r = [np.linalg.norm(place(sid, float(y))) for y in years]
    print(f"{sid}: closest in {years[np.argmin(r)]} years at {min(r):.2f} light-years")
    assert abs(years[np.argmin(r)] - when) < 1000 and (ly is None or abs(min(r) - ly) < 0.05)

# The clock: today at noon, ends at midnight, both monitors alike; zone as in JavaScript (Berlin in winter: -60)
lapse = lambda iso, hours, span: sky.property("lapse").call([dt.datetime.fromisoformat(iso).timestamp()*1000, -60, hours, span]).toVariant()
assert abs(lapse("2026-12-25T12:00+01:00", 24, 50000)["years"]) < 1 and abs(lapse("2026-12-25T18:00+01:00", 24, 50000)["years"] - 25000) < 1
assert abs(lapse("2026-12-25T00:00:01+01:00", 24, 50000)["years"] + 50000) < 2 and lapse("2026-12-25T23:59:59+01:00", 24, 50000)["edge"] < 1.01
assert abs(lapse("2026-12-25T07:30+01:00", 1, 10000)["years"]) < 1 and lapse("2026-12-25T07:30+01:00", 1, 10000)["edge"] == 1800

# The Sun moves in the sky of others, and constellations change
turn = lambda a, b: np.degrees(np.arccos(np.clip(np.dot(a, b), -1, 1)))
sun = [np.array(sky.property("toSun").call([table.property(systems["arcturus"][0]), y]).toVariant()) for y in (0, 50000)]
print(f"Arcturus: our Sun moves {turn(*sun):.1f} deg in 50,000 years"); assert turn(*sun) > 5
dipper = [dict((n, p) for n, p, _ in figures.property("seenFrom").call([js.toScriptValue([0, 0, 0]), y]).toVariant())["Ursa Major"] for y in (0, 100000)]
change = np.array([[turn(a, b), turn(c, d)] for (a, b), (c, d) in zip(*dipper)]); print("Ursa Major: lines change by up to %.1f deg in 100,000 years" % np.abs(change[:, 0] - change[:, 1]).max())
assert np.abs(change[:, 0] - change[:, 1]).max() > 2


def shot(**settings):
    v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(1280, 720)
    v.setInitialProperties({"direction": 2, "markSun": False, "showYear": False, "lapseSpan": 100000, **settings})
    v.setSource(QUrl.fromLocalFile(str(root/"package/contents/ui/StarView.qml"))); v.show()
    end = time.time() + 1.2
    while time.time() < end: app.processEvents()
    o = v.rootObject(); assert o.property("ready")
    img = v.grabWindow().convertToFormat(QImage.Format_RGBA8888)
    years, cam = o.property("epoch").toVariant()["years"], o.property("cam").toVariant(); v.close()
    a = np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.width(), 4)[..., :3].max(axis=2).astype(int)
    return a, years, cam

# Noon in the zone of this computer: "today", so the stars must be where the normal sky has them
noon = dt.datetime(2026, 12, 25, 12).timestamp()*1000
for sid in ("sun", "vega", "alpha-centauri"):
    fixed, _, cam = shot(system=sid, fixedTime=noon); moving, years, _ = shot(system=sid, fixedTime=noon, lapse=True)
    h, w = fixed.shape; stars = [s for s in motion.property("visible").call([table.property(systems[sid][0]), 0, js.toScriptValue(cam), w, h]).toVariant() if s[2] < 5.5 and 5 < s[0] < w - 5 and 5 < s[1] < h - 5]
    peak = lambda img, s: img[int(s[1]) - 2:int(s[1]) + 3, int(s[0]) - 2:int(s[0]) + 3].max()
    both = [(peak(fixed, s), peak(moving, s)) for s in stars]; ok = np.mean([a > 60 and b > 60 for a, b in both])
    print(f"{sid} {w}x{h}: {len(stars)} stars, {ok:.0%} in both pictures, mean brightness {np.mean(both, axis=0).round()}")
    assert abs(years) < 1 and ok > 0.97 and abs(np.subtract(*np.mean(both, axis=0))) < 25
later, years, _ = shot(system="sun", fixedTime=noon + 6*3600000, lapse=True)
assert abs(years - 50000) < 1 and (later > 60).sum() > 500

# No companion of a system drifts through its sky as a second sun
for sid, (i, s) in systems.items():
    cams = [sky.property("camera").call([noon, lat, 10, d]) for lat in (54, -54) for d in range(4)]
    mags = [min(st[2] for c in cams for st in motion.property("visible").call([table.property(i), float(y), c, 1920, 1080]).toVariant()) for y in (-100000, -50000, 0, 50000, 100000)]
    print(f"{sid}: brightest star at -100,000 ... +100,000 years: {np.round(mags, 1).tolist()}"); assert min(mags) > -6
# Canvases must be sharp on scaled displays: single pixels stay single pixels
v = QQuickView(); v.setResizeMode(QQuickView.SizeRootObjectToView); v.resize(320, 200)
c = QQmlComponent(v.engine()); c.setData(b"""import QtQuick
import "ui"
PixelCanvas { picture: (ctx, w, h) => { ctx.fillStyle = "black"; ctx.fillRect(0, 0, w, h); ctx.fillStyle = "white";
                                        for (let i = 5; i < w; i += 8) ctx.fillRect(i, 5, 1, 1); } }""", QUrl.fromLocalFile(str(root/"package/contents/test.qml")))
v.setContent(QUrl(), c, c.create()); v.show()
end = time.time() + 1
while time.time() < end: app.processEvents()
img = v.grabWindow(); dots = [img.pixelColor(x, 5).red() for x in range(5, img.width(), 8)]; v.close()
print(f"sharpness: single pixels of brightness {min(dots)} at a width of {img.width()}"); assert min(dots) > 250
print("all passed")
