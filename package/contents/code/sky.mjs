// === CONTEXT ===
// Purpose:     Where the camera points: turns time, place and direction into a camera in the star frame.
// Decisions:   The hypothetical planet keeps Earth's axis, latitude and rotation, so the sky of every system
//              can be compared directly with the one outside the window.
//              It turns at Earth's true rate, 23 h 56 min. Rejected: exactly 24 h - then the working hours
//              would show the same half of the sky all year, and the Sun's sky would not be the real one.
//              Looking "at our Sun" ignores the horizon and rolls the picture around the Sun at a steady rate.
//              Rejected: following it with the horizon level - the picture would whirl whenever the Sun
//              passes near the zenith, and look into the ground where it never rises (Vega from 54 N).
// Invariants:  Star frame = equatorial J2000 (x to RA 0 h, z to the north pole), as in tools/make_skies.py.
//              Star motion is a straight line at constant speed; good for the +-100,000 years on offer.
// Limitations: No precession (about 0.35 deg in 2026), no refraction, no aberration.
// Tests:       tests/test_sky.py
// === END CONTEXT ===
const RAD = Math.PI / 180;
export const TAN_V = Math.tan(30 * RAD);      // half the vertical field of view of 60 deg
const HEIGHT = 32;                            // of the camera in degrees; keeps the lower edge 2 deg above the horizon
export const TURN_RATE = 7.2921e-5;           // rad/s
export const AT_SUN = 4;                      // value of the Direction setting after the four compass points
export const OWN = 5;                         // the same: free azimuth and height

const cross = (a, b) => [a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0]];
const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
const mix = (a, x, b, y) => a.map((v, i) => v*x + b[i]*y);

/** Local sidereal time in rad: the angle by which the planet has turned. Time in ms since 1970. */
function turned(ms, longitude) {
    return ((280.46061837 + 360.98564736629*(ms / 86400000 - 10957.5) + longitude) % 360) * RAD;
}

function horizon(ms, latitude, longitude) {
    const t = turned(ms, longitude), p = latitude * RAD;
    const up = [Math.cos(p)*Math.cos(t), Math.cos(p)*Math.sin(t), Math.sin(p)];
    const east = [-Math.sin(t), Math.cos(t), 0];
    return { up, east, north: cross(up, east) };
}

/** Direction straight up. */
export function zenith(ms, latitude, longitude) { return horizon(ms, latitude, longitude).up; }

/** Altitude and azimuth (from north over east) of a direction, in degrees. */
export function altAz(ms, latitude, longitude, dir) {
    const h = horizon(ms, latitude, longitude);
    return [Math.asin(dot(h.up, dir)) / RAD, (Math.atan2(dot(h.east, dir), dot(h.north, dir)) / RAD + 360) % 360];
}

/** Camera axes with dir in the centre; the sky turns around it counterclockwise, once per turn of the planet. */
export function cameraAt(ms, longitude, dir) {
    const t = turned(ms, longitude), n = Math.hypot(dir[0], dir[1]);
    const right = [dir[1]/n, -dir[0]/n, 0], up = cross(right, dir);        // north up
    return { right: mix(right, Math.cos(t), up, -Math.sin(t)), up: mix(up, Math.cos(t), right, Math.sin(t)), fwd: dir };
}

/** Camera axes for a compass direction: 0 north, 1 east, 2 south, 3 west, or anything between; height of the centre in degrees. */
export function camera(ms, latitude, longitude, direction, height = HEIGHT) {
    const { up, east, north } = horizon(ms, latitude, longitude);
    const a = direction * Math.PI / 2;
    const fwd = mix(mix(north, Math.cos(a), east, Math.sin(a)), Math.cos(height*RAD), up, Math.sin(height*RAD));
    const right = mix(east, Math.cos(a), north, -Math.sin(a));
    return { right, up: cross(right, fwd), fwd };
}

/** Camera for the settings; sun = direction to our Sun, undefined in its own sky, where the view is south instead. */
export function view(ms, latitude, longitude, direction, azimuth, height, sun) {
    if (direction === OWN) return camera(ms, latitude, longitude, azimuth/90, height);
    if (direction !== AT_SUN) return camera(ms, latitude, longitude, direction);
    return sun ? cameraAt(ms, longitude, sun) : camera(ms, latitude, longitude, 2);
}

/** Local time "2026-06-21 00:00" in ms since 1970; NaN if it is none. */
export function parseTime(text) {
    const m = /^\s*([1-9]\d{3})-(\d\d?)-(\d\d?)[ T]+(\d\d?):(\d\d)\s*$/.exec(text);
    if (!m) return NaN;
    const [year, month, day, hour, minute] = m.slice(1).map(Number), d = new Date(year, month - 1, day, hour, minute);
    return d.getMonth() === month - 1 && d.getDate() === day && hour < 24 && minute < 60 ? d.getTime() : NaN;
}

/** Time for which the sky is shown: mode 0 now, 1 shifted by days and hours, 2 standing still at the given time (now if invalid). */
export function shownTime(ms, mode, days, hours, text) {
    if (mode === 1) return ms + (days*24 + hours)*3600000;
    return mode === 2 ? parseTime(text) || ms : ms;
}

/** The system on show in the tour; taken from the clock, so that all monitors and the lock screen agree. */
export function tourStop(systems, minutes, ms) { return systems[Math.floor(ms / 60000 / minutes) % systems.length]; }

/**
 * The time-lapse: { years from today, seconds to the nearest jump from the end of a run back to its start }.
 * Runs start at local midnight or whole multiples of their length after it, so that today is in the middle and all
 * monitors agree. zone = minutes as from Date.getTimezoneOffset().
 */
export function lapse(ms, zone, hours, span) {
    const phase = ((ms - zone*60000) / 3600000 / hours) % 1;
    return { years: (2*phase - 1)*span, edge: Math.min(phase, 1 - phase)*hours*3600 };
}

/** Text for it, to the nearest century. */
export function yearText(years) {
    const about = `${Math.round(Math.abs(years)/100)*100}`.replace(/\B(?=(\d{3})+$)/g, ",");
    return about === "0" ? "today" : years > 0 ? `in ${about} years` : `${about} years ago`;
}

/** Place of a system in light-years after so many years. */
export function place(system, years) { return system.pos.map((v, i) => v + system.vel[i]*years/1000); }

/** Direction from a system to our Sun; undefined for the Sun itself. */
export function toSun(system, years) {
    const p = place(system, years), r = Math.hypot(p[0], p[1], p[2]);
    return system.id === "sun" ? undefined : p.map(v => -v/r);
}

// CTX: The star of the hypothetical planet, shown on request.
// Decisions: It stands where our Sun stands in Earth's sky, so it rises and sets at the user's own times and follows the
//            seasons. The planet is as far away as needed to get as much light as Earth. Then the size of the disc
//            depends on the temperature alone, and giants need no special case.
// Used-by: ui/StarView.qml, shaders-src/sky.frag (colour and radius)
/** Direction to the star; the Sun's place for the date, good to 0.02 deg. */
export function sunlight(ms) {
    const d = ms / 86400000 - 10957.5, g = (357.528 + 0.9856003*d)*RAD, e = 23.439*RAD;
    const l = (280.460 + 0.9856474*d + 1.915*Math.sin(g) + 0.020*Math.sin(2*g))*RAD;
    return [Math.cos(l), Math.cos(e)*Math.sin(l), Math.sin(e)*Math.sin(l)];
}

/** Radius of its disc in rad. */
export function discRadius(kelvin) { return 0.2666*RAD*Math.pow(5772/kelvin, 2); }

/** Its light in red, green and blue, compared with the Sun at the same brightness (black bodies at 610, 550, 465 nm). */
export function lightColour(kelvin) {
    const planck = (nm, t) => 1/(Math.exp(14387769/nm/t) - 1);
    const c = [610, 550, 465].map(nm => planck(nm, kelvin)/planck(nm, 5772)), y = 0.2126*c[0] + 0.7152*c[1] + 0.0722*c[2];
    return c.map(v => v/y);
}

/** How well the stars are seen, 0..1, for the height of the star in degrees: none by day, all at the end of twilight. */
export function darkness(altitude) {
    const t = Math.min(1, Math.max(0, (-4 - altitude)/12));
    return t*t*(3 - 2*t);
}

// Light on the ground for the height of the Sun: powers of ten of lux at sunrise, at the ends of the three twilights, by day
const HEIGHTS = [-90, -18, -12, -6, 0, 10, 30, 90], LUX = [-12, -3.2, -2.1, 0.53, 2.6, 4.0, 4.7, 5.1];
const between = (x, xs, ys) => {
    const i = Math.max(1, Math.min(xs.length - 1, xs.findIndex(v => v >= x)));
    return ys[i - 1] + (ys[i] - ys[i - 1])*(x - xs[i - 1])/(xs[i] - xs[i - 1]);
};
/** Height at which the Sun gives as much light as a star at the given height, that is so many times as bright as the Sun (< 1). */
export function equalHeight(height, light) { return Math.max(-90, between(between(height, HEIGHTS, LUX) + Math.log10(light), LUX, HEIGHTS)); }

/** Brightness of the sky, 0..1, for the height of the star in degrees. */
export function skyLevel(altitude) {
    const t = Math.min(1, Math.max(0, (altitude + 17)/23));
    return Math.pow(t*t*(3 - 2*t), 3);
}

/** Position of a direction in the picture, 0..1 from the top left; null when behind the camera. */
export function project(cam, dir, aspect) {
    const z = dot(cam.fwd, dir);
    return z <= 0 ? null : [0.5 + dot(cam.right, dir)/z/TAN_V/aspect/2, 0.5 - dot(cam.up, dir)/z/TAN_V/2];
}
