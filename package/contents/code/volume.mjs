// === CONTEXT ===
// Purpose:     Draw the star map: the stars around the Sun in space, with optional aids for reading it.
// Decisions:   Drawn with a 2D canvas on the CPU. At one turn per day a new picture is needed only every few
//              seconds, so a few thousand dots cost next to nothing. Rejected: Qt Quick 3D - an extra package on
//              the target, and lines and labels would still need a second layer.
//              The map turns once in exactly 24 h by the clock (UTC); unlike the sky it has no true rate to follow.
//              Slow turning alone shows no depth. Therefore: perspective, fading with distance, stems down to the
//              galactic plane, and rings in it.
// Invariants:  STARS is sorted by luminosity, brightest first: visible() keeps the first COUNT, and labels are
//              placed in that order, so the brightest win where names would overlap.
// Related:     code/stars.mjs (written by tools/make_volume.py), called by ui/VolumeMap.qml
// Tests:       tests/test_volume.py
// === END CONTEXT ===
import { STARS } from "stars.mjs";

const TILT = 24 * Math.PI / 180;        // camera height above the galactic plane
const DISTANCE = 3.0;                   // of the camera from the Sun, in map radii
const SIZE = 0.52;                      // map radius on screen, in picture heights
const COUNT = 4000;                     // stars drawn at most, also in tools/make_volume.py
const BRIGHT = 80;                      // so many of the brightest get a stem and a label; more is a thicket

/** Turn of the map in rad for a time in ms since 1970. */
export function turn(ms, turnsPerDay) { return (ms / 86400000 * turnsPerDay % 1) * 2 * Math.PI; }

/** Largest speed of a star in pixels per second. */
export function speed(turnsPerDay, height) { return turnsPerDay * 2*Math.PI/86400 * SIZE*height * DISTANCE/(DISTANCE - 1); }

export function visible(radius) { return STARS.filter(s => Math.hypot(s[0], s[1], s[2]) <= radius).slice(0, COUNT); }

/** Returns a function: position in light-years -> [x, y in pixels, scale (1 at the Sun), nearness 0..1]. */
export function projector(angle, radius, width, height) {
    const c = Math.cos(angle), s = Math.sin(angle), ct = Math.cos(TILT), st = Math.sin(TILT);
    return p => {
        const x = (p[0]*c - p[1]*s)/radius, y = (p[0]*s + p[1]*c)/radius, z = p[2]/radius;
        const scale = DISTANCE/(DISTANCE + y*ct - z*st), k = SIZE*height*scale;
        return [width/2 + x*k, height/2 - (y*st + z*ct)*k, scale, Math.min(1, Math.max(0, 0.5 - (y*ct - z*st)/2))];
    };
}

function colour(ci) {                   // same scale as in shaders-src/sky.frag, slightly paler
    const blue = [165, 195, 255], white = [255, 248, 236], red = [255, 165, 95];
    const t = Math.min(1, Math.max(0, ci < 0.45 ? (ci + 0.3)/0.75 : (ci - 0.45)/1.3));
    const [a, b] = ci < 0.45 ? [blue, white] : [white, red];
    return a.map((v, i) => Math.round(v + (b[i] - v)*t)).join(",");
}

/** show: { grid, rings, stems, labels, sun } */
export function draw(ctx, width, height, angle, radius, stars, show) {
    const at = projector(angle, radius, width, height), u = height/1080;
    const boxes = [];                                               // taken by text or the Sun's ring
    const line = (a, b) => { ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); };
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
            line(at([d, -e, 0]), at([d, e, 0])); line(at([-e, d, 0]), at([e, d, 0]));
        }
        ctx.stroke();
    }
    if (show.rings) {
        ctx.strokeStyle = "rgba(95,135,185,0.42)"; ctx.lineWidth = u;
        ctx.fillStyle = "rgba(130,165,210,0.75)";
        for (let i = 1; i <= 4; i++) {
            const r = i*radius/4;
            ctx.beginPath();
            for (let k = 0; k <= 120; k++) {
                const p = at([r*Math.cos(k*Math.PI/60), r*Math.sin(k*Math.PI/60), 0]);
                k ? ctx.lineTo(p[0], p[1]) : ctx.moveTo(p[0], p[1]);
            }
            ctx.stroke();
            const p = at([r*Math.cos(-angle - 1.2), r*Math.sin(-angle - 1.2), 0]);      // stays at the front
            ctx.fillText(`${r} ly`, p[0] + 4*u, p[1] + 9*u);
            boxes.push([p[0], p[1] + u, p[0] + 50*u, p[1] + 17*u]);
        }
        ctx.beginPath(); line(at([radius, 0, 0]), at([radius*1.08, 0, 0])); ctx.stroke();
        const p = at([radius*1.10, 0, 0]);
        ctx.textAlign = p[0] < width/2 ? "right" : "left";
        ctx.fillText("Galactic centre", p[0], p[1]);
        ctx.textAlign = "left";
    }

    const placed = stars.map(s => at(s));
    if (show.stems) {
        ctx.lineWidth = u;
        for (const above of [true, false]) {
            ctx.strokeStyle = above ? "rgba(120,170,220,0.30)" : "rgba(215,150,110,0.30)";
            ctx.beginPath();
            for (let i = 0; i < Math.min(BRIGHT, stars.length); i++) {
                const s = stars[i];
                if (s[2] > 0 === above) line(placed[i], at([s[0], s[1], 0]));
            }
            ctx.stroke();
        }
    }
    for (let i = stars.length - 1; i >= 0; i--) {                   // brightest last, on top
        const [x, y, scale, near] = placed[i], m = stars[i][3];
        if (x < -20 || x > width + 20 || y < -20 || y > height + 20) continue;
        const r = (0.6 + 2.7*Math.pow(10, -0.13*m))*Math.pow(100/radius, 0.3)*scale*u, rgb = colour(stars[i][4]);
        const light = (0.35 + 0.65*near)*Math.min(1, 0.45 + 0.07*Math.max(0, 11 - m));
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
        if (!s[5] || s[5] === "Sun" || i >= BRIGHT && Math.hypot(s[0], s[1], s[2]) > radius/8) return;
        const [x, y, scale, near] = placed[i];
        label(s[5], x, y, 9*u*scale, `rgba(200,212,228,${0.30 + 0.5*near})`);
    });
}
