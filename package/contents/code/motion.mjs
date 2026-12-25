// === CONTEXT ===
// Purpose:     Draw the stars of the time-lapse, each at its own place for the time.
// Decisions:   Drawn one by one on a 2D canvas. The sky shader cannot do it: its data texture is built ahead, and
//              QML has no reliable way to make a new one (tools/make_skies.py tells why).
// Invariants:  Size and brightness of the dots follow star() in shaders-src/sky.frag, so that switching the
//              time-lapse on does not change the look of the sky.
//              Limit of 6.5 mag and 0.1 light-years around the system as in tools/make_skies.py.
// Related:     code/moving.mjs (written by tools/make_motion.py), called by ui/MovingStars.qml
// Tests:       tests/test_motion.py
// === END CONTEXT ===
import { STARS } from "moving.mjs";
import { TAN_V, place } from "sky.mjs";

const TINTS = 24;                       // steps of colour, B-V from -0.4 to 2.0
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v)*Math.min(1, Math.max(0, t)));
const COLOURS = Array.from({ length: TINTS + 1 }, (_, i) => {
    const ci = i/TINTS*2.4 - 0.4;
    return ci < 0.45 ? mix([0.55, 0.68, 1.0], [1.0, 0.97, 0.92], (ci + 0.3)/0.75) : mix([1.0, 0.97, 0.92], [1.0, 0.55, 0.25], (ci - 0.45)/1.3);
});

/** The visible stars as [x, y in pixels, magnitude, colour index]. */
export function visible(system, years, cam, width, height) {
    const [px, py, pz] = place(system, years), t = years/1000, k = height/2/TAN_V, out = [];
    const [rx, ry, rz] = cam.right, [ux, uy, uz] = cam.up, [fx, fy, fz] = cam.fwd;
    for (const s of STARS) {
        const x = s[0] + s[3]*t - px, y = s[1] + s[4]*t - py, z = s[2] + s[5]*t - pz;
        const front = x*fx + y*fy + z*fz;
        if (front <= 0) continue;
        const sx = width/2 + (x*rx + y*ry + z*rz)/front*k, sy = height/2 - (x*ux + y*uy + z*uz)/front*k;
        if (sx < -9 || sx > width + 9 || sy < -9 || sy > height + 9) continue;
        const r2 = x*x + y*y + z*z, mag = s[6] + 2.5*Math.log10(r2);
        if (mag <= 6.5 && r2 > 0.01) out.push([sx, sy, mag, s[7]]);
    }
    return out;
}

export function draw(ctx, width, height, stars) {
    ctx.clearRect(0, 0, width, height);
    const pix = 2*TAN_V/height;
    for (const [x, y, mag, ci] of stars) {
        const r = Math.max(0.9, 0.0005/pix)*(1 + 0.22*Math.max(4 - mag, 0)), light = Math.pow(10, -0.2*(mag - 3));
        const tint = COLOURS[Math.round(Math.min(1, Math.max(0, (ci + 0.4)/2.4))*TINTS)];
        // The shader adds light, then applies the monitor's curve; here the curve is applied to the result
        const shade = (level, alpha) => `rgba(${tint.map(c => Math.round(255*Math.pow(Math.min(1, c*level), 1/2.2))).join(",")},${alpha})`;
        if (light < 0.9) {
            for (const [size, alpha] of [[1.65, 0.40], [0.85, 0.85]]) {      // two soft squares pass for a small round dot
                ctx.fillStyle = shade(light, alpha);
                ctx.fillRect(x - size*r, y - size*r, 2*size*r, 2*size*r);
            }
        } else {
            const g = ctx.createRadialGradient(x, y, 0, x, y, 2.6*r);
            for (const q of [0, 0.25, 0.4, 0.55, 0.7, 0.85]) {
                const level = light*(Math.exp(-q*q*6.76) + 0.04*Math.exp(-q*q*6.76/6));
                g.addColorStop(q, shade(level, Math.min(1, Math.pow(level, 1/2.2))));
            }
            g.addColorStop(1, shade(0.02, 0));
            ctx.fillStyle = g;
            ctx.beginPath(); ctx.arc(x, y, 2.6*r, 0, 2*Math.PI); ctx.fill();
        }
    }
}
