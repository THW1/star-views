// === CONTEXT ===
// Purpose:     Draw Earth's constellations into the sky of another system, where they look distorted.
// Decisions:   Straight lines on the screen are correct: the camera's projection turns great circles into them.
//              A 2D canvas above the sky shader, because it also has to draw text; it exists only when switched on.
// Invariants:  A star closer to the system than 0.1 light-years has no direction (it is the host itself); the
//              lines to it are left out. The same limit as in tools/make_skies.py.
// Constraints: The JavaScript of QML has no Array.flat().
// Related:     code/constellations.mjs (written by tools/make_constellations.py), called by ui/StarView.qml
// Tests:       tests/test_figures.py
// === END CONTEXT ===
import { POINTS, FIGURES } from "constellations.mjs";
import { TAN_V } from "sky.mjs";

const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const LONG = Math.cos(30*Math.PI/180);
const FRONT = 0.1;              // lines are cut where they pass behind the camera

/** The figures as [name, [[direction, direction], ...], direction of the name] for a place in light-years and a time. */
export function seenFrom(pos, years = 0) {
    const dirs = POINTS.map(p => {
        const d = pos.map((v, i) => p[i] + p[i + 3]*years/1000 - v), r = Math.hypot(d[0], d[1], d[2]);
        return r < 0.1 ? null : d.map(v => v/r);
    });
    return FIGURES.map(([name, chains]) => {
        const pairs = [], stars = [...new Set([].concat(...chains))].map(i => dirs[i]).filter(d => d);
        for (const c of chains) for (let i = 1; i < c.length; i++) if (dirs[c[i - 1]] && dirs[c[i]]) pairs.push([dirs[c[i - 1]], dirs[c[i]]]);
        const sum = [0, 1, 2].map(k => stars.reduce((s, d) => s + d[k], 0)), n = Math.hypot(sum[0], sum[1], sum[2]);
        return [name, pairs, sum.map(v => v/n)];
    });
}

export function draw(ctx, width, height, cam, figures, names) {
    const u = height/1080, k = height/2/TAN_V;
    const view = d => [dot(cam.right, d), dot(cam.up, d), dot(cam.fwd, d)];
    const screen = v => [width/2 + v[0]/v[2]*k, height/2 - v[1]/v[2]*k];
    const cut = (a, b) => a[2] >= FRONT ? a : a.map((v, i) => v + (b[i] - v)*(FRONT - a[2])/(b[2] - a[2]));
    ctx.clearRect(0, 0, width, height);
    ctx.lineWidth = 1.2*u;
    // Lines longer than any on Earth's sky come from near stars that moved far; fainter, or they hide the rest
    for (const long of [true, false]) {
      ctx.strokeStyle = long ? "rgba(110,150,205,0.16)" : "rgba(110,150,205,0.38)";
      ctx.beginPath();
      for (const [, pairs] of figures) for (const pair of pairs) {
        if (dot(pair[0], pair[1]) < LONG !== long) continue;
        const [a, b] = pair.map(view);
        if (a[2] < FRONT && b[2] < FRONT) continue;
        const p = screen(cut(a, b)), q = screen(cut(b, a)), l = Math.hypot(q[0] - p[0], q[1] - p[1]);
        if (Math.max(p[0], q[0]) < 0 || Math.min(p[0], q[0]) > width || Math.max(p[1], q[1]) < 0 || Math.min(p[1], q[1]) > height) continue;
        const gap = Math.min(7*u, l/4)/l, dx = (q[0] - p[0])*gap, dy = (q[1] - p[1])*gap;     // leaves the stars free
        ctx.moveTo(p[0] + dx, p[1] + dy); ctx.lineTo(q[0] - dx, q[1] - dy);
      }
      ctx.stroke();
    }
    if (!names) return;
    ctx.font = `${Math.round(14*u)}px sans-serif`;
    ctx.textAlign = "center"; ctx.fillStyle = "rgba(130,165,210,0.60)";
    for (const [name, , middle] of figures) {
        const v = view(middle);
        if (v[2] < FRONT) continue;
        const p = screen(v);
        if (p[0] > 0 && p[0] < width && p[1] > 0 && p[1] < height) ctx.fillText(name, p[0], p[1]);
    }
}
