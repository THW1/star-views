// === CONTEXT ===
// Purpose:     Draw the star map: the stars around the Sun in space, with optional aids for reading it.
// Decisions:   Drawn with a 2D canvas on the CPU. At one turn per day a new picture is needed only every few
//              seconds, so a few thousand dots cost next to nothing. Rejected: Qt Quick 3D - an extra package on
//              the target, and lines and labels would still need a second layer.
//              The map turns once in exactly 24 h by the clock (UTC); unlike the sky it has no true rate to follow.
//              Slow turning alone shows no depth. Therefore: perspective, fading with distance, stems down to the
//              galactic plane, and rings in it.
//              Zooming moves the camera towards the Sun instead of enlarging the picture: near stars spread out,
//              the rest of the map stays behind them. From 4x on the camera is inside the map, so everything
//              close to it or behind it is cut off (NEAR), and stars fade in there.
// Invariants:  STARS is sorted by luminosity, brightest first: visible() keeps the first COUNT, and labels are
//              placed in that order, so the brightest win where names would overlap.
// Related:     code/stars.mjs (written by tools/make_volume.py), called by ui/VolumeMap.qml
// Tests:       tests/test_volume.py
// === END CONTEXT ===
import { STARS } from "stars.mjs";

const TILT = 24 * Math.PI / 180;        // camera height above the galactic plane
const DISTANCE = 3.0;                   // of the camera from the Sun at zoom 1, in map radii
const NEAR = 0.35;                      // nearest visible depth, as a part of the camera's distance from the Sun
const SIZE = 0.52;                      // map radius on screen, in picture heights
const COUNT = 4000;                     // stars drawn at most, also in tools/make_volume.py
const EDGE = 0.03;                      // moving stars fade in and out in this outer part of the map
const BRIGHT = 80;                      // so many of the brightest get a stem and a label; more is a thicket

/** Turn of the map in rad for a time in ms since 1970. */
export function turn(ms, turnsPerDay) { return (ms / 86400000 * turnsPerDay % 1) * 2 * Math.PI; }

/** Largest speed of a star in pixels per second, from the turning alone. */
export function speed(turnsPerDay, height, zoom) {
    return turnsPerDay * 2*Math.PI/86400 * SIZE*height * (zoom === 1 ? DISTANCE/(DISTANCE - 1) : 3.6);     // 3.6: found by trying
}

/** Speed from its own motion, for a star of 50 km/s, faster than two of three; years = in one second of the time-lapse. */
export function drift(years, radius, height, zoom) { return years * 0.00017/radius * SIZE*height * zoom*DISTANCE/(DISTANCE - 1); }

/** The stars of the map so many years from today, each as in STARS with its place at that time, and how far it has faded in. */
export function visible(radius, years) {
    const t = years/1000, out = [];
    for (let i = 0; i < STARS.length && out.length < COUNT; i++) {
        const s = STARS[i], x = s[0] + s[6]*t, y = s[1] + s[7]*t, z = s[2] + s[8]*t, r = Math.sqrt(x*x + y*y + z*z);
        if (r <= radius) out.push([x, y, z, s[3], s[4], s[5], t ? Math.min(1, (1 - r/radius)/EDGE) : 1]);
    }
    return out;
}

/**
 * Returns a function: position in light-years -> [x, y in pixels, scale (1 at the Sun), nearness 0..1, depth].
 * Depth is measured from the nearest visible plane; where it is negative, x and y mean nothing.
 */
export function projector(angle, radius, width, height, zoom = 1) {
    const d = DISTANCE/zoom, front = Math.max(NEAR*d, d - 1);
    const c = Math.cos(angle), s = Math.sin(angle), ct = Math.cos(TILT), st = Math.sin(TILT);
    return p => {
        const x = (p[0]*c - p[1]*s)/radius, y = (p[0]*s + p[1]*c)/radius, z = p[2]/radius;
        const depth = d + y*ct - z*st, scale = d/depth, k = SIZE*height*zoom*scale;
        return [width/2 + x*k, height/2 - (y*st + z*ct)*k, scale, Math.min(1, Math.max(0, 1 - (depth - front)/(d + 1 - front))), depth - NEAR*d];
    };
}

function colour(ci) {                   // same scale as in shaders-src/sky.frag, slightly paler
    const blue = [165, 195, 255], white = [255, 248, 236], red = [255, 165, 95];
    const t = Math.min(1, Math.max(0, ci < 0.45 ? (ci + 0.3)/0.75 : (ci - 0.45)/1.3));
    const [a, b] = ci < 0.45 ? [blue, white] : [white, red];
    return a.map((v, i) => Math.round(v + (b[i] - v)*t)).join(",");
}

/** Radii of the rings: quarters of the map, and four round steps close to the Sun when zoomed in. */
export function ringRadii(radius, zoom) {
    const outer = [1, 2, 3, 4].map(i => i*radius/4);
    if (zoom === 1) return outer;
    const step = [50, 25, 10, 5, 2.5, 1].find(s => s <= radius/4/zoom);
    return [1, 2, 3, 4].map(i => i*step).concat(outer.filter(r => r > 4*step));
}

/** show: { grid, rings, stems, labels, sun } */
export function draw(ctx, width, height, angle, radius, zoom, stars, show) {
    const at = projector(angle, radius, width, height, zoom), u = height/1080;
    const boxes = [];                                               // taken by text or the Sun's ring
    const line = (a, b) => {                                        // between two places in space, cut at the near plane
        let p = at(a), q = at(b);
        if (p[4] < 0 && q[4] < 0) return;
        const cut = (from, to, f, t) => at(from.map((v, i) => v + (to[i] - v)*f/(f - t)*1.0001));
        if (p[4] < 0) p = cut(a, b, p[4], q[4]); else if (q[4] < 0) q = cut(b, a, q[4], p[4]);
        ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]);
    };
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#07080b";
    ctx.fillRect(0, 0, width, height);
    ctx.font = `${Math.round(13*u)}px sans-serif`;
    ctx.textBaseline = "middle";

    if (show.grid) {
        ctx.strokeStyle = "rgba(95,125,165,0.20)"; ctx.lineWidth = u;
        ctx.beginPath();
        for (let i = -4; i <= 4; i++) {
            const d = i*radius/5, e = Math.sqrt(radius*radius - d*d);
            line([d, -e, 0], [d, e, 0]); line([-e, d, 0], [e, d, 0]);
        }
        ctx.stroke();
    }
    if (show.rings) {
        ctx.strokeStyle = "rgba(95,135,185,0.42)"; ctx.lineWidth = u;
        ctx.fillStyle = "rgba(130,165,210,0.75)";
        const radii = ringRadii(radius, zoom), pointer = zoom === 1 ? radius : radii[3];
        for (const r of radii) {
            const on = k => [r*Math.cos(k*Math.PI/60), r*Math.sin(k*Math.PI/60), 0];
            ctx.beginPath();
            for (let k = 0; k < 120; k++) line(on(k), on(k + 1));
            ctx.stroke();
            const p = at([r*Math.cos(-angle - 1.2), r*Math.sin(-angle - 1.2), 0]);      // stays at the front
            if (p[4] < 0) continue;
            ctx.fillText(`${r} ly`, p[0] + 4*u, p[1] + 9*u);
            boxes.push([p[0], p[1] + u, p[0] + 50*u, p[1] + 17*u]);
        }
        ctx.beginPath(); line([pointer, 0, 0], [pointer*1.08, 0, 0]); ctx.stroke();
        const p = at([pointer*1.10, 0, 0]);
        ctx.textAlign = p[0] < width/2 ? "right" : "left";
        if (p[4] > 0) ctx.fillText("Galactic centre", p[0], p[1]);
        ctx.textAlign = "left";
    }

    const placed = stars.map(s => at(s));
    const inPicture = p => p[4] > 0 && p[0] > 0 && p[0] < width && p[1] > 0 && p[1] < height;
    // Stems and names: the brightest of the map, and those with a name near the Sun, a larger part of them when zoomed in
    const chosen = (s, i) => i < BRIGHT || s[5] && Math.hypot(s[0], s[1], s[2]) < radius/8*Math.sqrt(zoom);
    if (show.stems) {
        ctx.lineWidth = u;
        for (const above of [true, false]) {
            ctx.strokeStyle = above ? "rgba(120,170,220,0.30)" : "rgba(215,150,110,0.30)";
            ctx.beginPath();
            stars.forEach((s, i) => { if (s[2] > 0 === above && chosen(s, i) && (zoom === 1 || inPicture(placed[i]))) line(s, [s[0], s[1], 0]); });
            ctx.stroke();
        }
    }
    for (let i = stars.length - 1; i >= 0; i--) {                   // brightest last, on top
        const [x, y, scale, near, depth] = placed[i], m = stars[i][3];
        if (depth < 0 || x < -20 || x > width + 20 || y < -20 || y > height + 20) continue;
        const r = (0.6 + 2.7*Math.pow(10, -0.13*m))*Math.pow(100/radius, 0.3)*Math.sqrt(zoom)*scale*u, rgb = colour(stars[i][4]);
        const light = Math.min(1, depth*zoom*8)*(0.35 + 0.65*near)*Math.min(1, 0.45 + 0.07*Math.max(0, 11 - m))*stars[i][6];
        const disc = (size, alpha) => {
            ctx.fillStyle = `rgba(${rgb},${alpha})`;
            ctx.beginPath(); ctx.arc(x, y, size, 0, 2*Math.PI); ctx.fill();
        };
        if (i < BRIGHT) { disc(3.2*r, 0.06*light); disc(2.0*r, 0.14*light); }
        if (r > 1.2) disc(r, light);
        else {                                                      // a square of this size looks the same, much faster
            ctx.fillStyle = `rgba(${rgb},${light})`;
            ctx.fillRect(x - 0.89*r, y - 0.89*r, 1.78*r, 1.78*r);
        }
    }

    const sun = at([0, 0, 0]);
    if (show.sun) {
        ctx.strokeStyle = "rgba(255,216,144,0.7)"; ctx.lineWidth = u;
        ctx.beginPath(); ctx.arc(sun[0], sun[1], 11*u, 0, 2*Math.PI); ctx.stroke();
        boxes.push([sun[0] - 12*u, sun[1] - 12*u, sun[0] + 12*u, sun[1] + 12*u]);
    }
    const label = (text, x, y, gap, style) => {                     // right of the star, else left, else not at all
        const w = ctx.measureText(text).width;
        for (const left of [x + gap, x - gap - w]) {
            const box = [left, y - 8*u, left + w, y + 8*u];
            if (boxes.some(b => box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1])) continue;
            boxes.push(box); ctx.fillStyle = style; ctx.fillText(text, left, y);
            return;
        }
    };
    if (show.sun || show.labels) label("Sun", sun[0], sun[1], 15*u, "rgba(255,216,144,0.85)");
    if (show.labels) stars.forEach((s, i) => {
        const [x, y, scale, near] = placed[i];
        if (!s[5] || s[5] === "Sun" || !chosen(s, i) || !inPicture(placed[i])) return;
        label(s[5], x, y, 9*u*Math.sqrt(scale*Math.sqrt(zoom)), `rgba(200,212,228,${0.30 + 0.5*near})`);
    });
}
