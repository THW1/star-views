// === CONTEXT ===
// Purpose:     Where the camera points: turns time, place and direction into a camera in the star frame.
// Decisions:   The hypothetical planet keeps Earth's axis, latitude and rotation, so the sky of every system
//              can be compared directly with the one outside the window.
//              It turns at Earth's true rate, 23 h 56 min. Rejected: exactly 24 h - then the working hours
//              would show the same half of the sky all year, and the Sun's sky would not be the real one.
// Invariants:  Star frame = equatorial J2000 (x to RA 0 h, z to the north pole), as in tools/make_skies.py.
// Limitations: No precession (about 0.35 deg in 2026), no refraction, no aberration.
// Tests:       tests/test_sky.py
// === END CONTEXT ===
const RAD = Math.PI / 180;
export const TAN_V = Math.tan(30 * RAD);      // half the vertical field of view of 60 deg
const ALTITUDE = 32 * RAD;                    // camera height; keeps the lower edge 2 deg above the horizon
export const TURN_RATE = 7.2921e-5;           // rad/s

const cross = (a, b) => [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]];
const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const mix = (a, x, b, y) => a.map((v, i) => v*x + b[i]*y);

/** Camera axes for a time in ms since 1970; direction 0 north, 1 east, 2 south, 3 west. */
export function camera(ms, latitude, longitude, direction) {
    const days = ms / 86400000 - 10957.5;
    const t = ((280.46061837 + 360.98564736629*days + longitude) % 360) * RAD, p = latitude * RAD;
    const up = [Math.cos(p)*Math.cos(t), Math.cos(p)*Math.sin(t), Math.sin(p)];
    const east = [-Math.sin(t), Math.cos(t), 0], north = cross(up, east);
    const a = direction * Math.PI / 2;
    const fwd = mix(mix(north, Math.cos(a), east, Math.sin(a)), Math.cos(ALTITUDE), up, Math.sin(ALTITUDE));
    const right = mix(east, Math.cos(a), north, -Math.sin(a));
    return { right, up: cross(right, fwd), fwd };
}

/** Position of a direction in the picture, 0..1 from the top left; null when behind the camera. */
export function project(cam, dir, aspect) {
    const z = dot(cam.fwd, dir);
    return z <= 0 ? null : [0.5 + dot(cam.right, dir)/z/TAN_V/aspect/2, 0.5 - dot(cam.up, dir)/z/TAN_V/2];
}
