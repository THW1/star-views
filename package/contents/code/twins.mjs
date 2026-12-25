// === CONTEXT ===
// Purpose:     Second suns: where the companion of a double star stands in the planet's sky, and how bright it is.
// Decisions:   The planet circles the brighter star, or both at Capella, where the two are too close together for that.
//              Real orbits at the date of the sky; the time-lapse does not move them, at its pace they would only flicker.
//              Only for the systems on offer whose companion is within 0.1 light-years (left out of images/*.png).
// Constraints: Orbits, temperatures, radii and magnitudes as listed in Wikipedia in December 2026, with two corrections
//              against measured places: 61 Cygni's node is turned by 180 deg (else B stands on the wrong side of A), and
//              Alpha Centauri's periastron is 1955.57 (Pourbaix 2002) instead of 1875.66 + 79.762 (else B is 2 deg off).
// Limitations: Capella's phase depends on an uncertain direction of its almost circular orbit.
// Related:     code/sky.mjs, ui/StarView.qml, ui/config.qml, shaders-src/sky.frag
// Tests:       tests/test_host.py
// === END CONTEXT ===
import { equalHeight, sunlight } from "sky.mjs";

const RAD = Math.PI/180;
// Orbit of B around A: period (years), axis (AU), eccentricity, inclination, node, periastron (deg), time of periastron (year).
// planet = distance from the Sun's place in AU for as much light as on Earth. kelvin, radius and light (visible, in Suns) of B.
const TWINS = {
    "alpha-centauri": { orbit: [79.762, 23.299, 0.51947, 79.243, 205.073, 231.519, 1955.57], planet: 1.227, kelvin: 5154, radius: 0.864, light: 0.445 },
    "sirius": { orbit: [50.1284, 19.8, 0.59142, 136.336, 45.4, 149.161, 1994.5715], planet: 4.974, kelvin: 25000, radius: 0.0081, light: 0.0029 },
    "61-cygni": { orbit: [707.1, 86.76, 0.4424, 52.99, 175.73, 150.61, 2396.86], planet: 0.387, kelvin: 4174, radius: 0.594, light: 0.0437 },
    "procyon": { orbit: [40.84, 15.137, 0.39785, 31.408, 100.683, 89.23, 1968.076], planet: 2.655, kelvin: 7740, radius: 0.012, light: 0.00054 },
    // share = part of the way to B at which the common centre lies; radiusA in Suns
    "capella": { orbit: [0.284794, 0.74272, 0.00089, 137.156, 40.522, 162.6, 1990.6991], planet: 12.30, kelvin: 5730, radius: 8.7, light: 73, share: 0.49, radiusA: 12.0 }
};

export function known(id) { return id in TWINS; }

/** Place of B seen from A, in AU, in the star frame. */
export function orbit(system, ms) {
    const [period, axis, e, inclination, node, periastron, epoch] = TWINS[system.id].orbit;
    const year = 2000 + (ms/86400000 - 10957.5)/365.25, m = 2*Math.PI*((year - epoch)/period % 1);
    let a = m;
    for (let i = 0; i < 20; i++) a -= (a - e*Math.sin(a) - m)/(1 - e*Math.cos(a));          // Kepler's equation
    const r = axis*(1 - e*Math.cos(a)), u = 2*Math.atan(Math.sqrt((1 + e)/(1 - e))*Math.tan(a/2)) + periastron*RAD;
    const n = node*RAD, c = Math.cos(inclination*RAD);
    // Towards north, east and away from us, as seen from the Sun; then into the star frame
    const p = [r*(Math.cos(n)*Math.cos(u) - Math.sin(n)*Math.sin(u)*c), r*(Math.sin(n)*Math.cos(u) + Math.cos(n)*Math.sin(u)*c), r*Math.sin(u)*Math.sin(inclination*RAD)];
    const d = Math.hypot(...system.pos), [x, y, z] = system.pos.map(v => v/d), w = Math.hypot(x, y);
    const north = [-x*z/w, -y*z/w, w], east = [-y/w, x/w, 0], away = [x, y, z];
    return [0, 1, 2].map(i => p[0]*north[i] + p[1]*east[i] + p[2]*away[i]);
}

/** Both stars in the sky: { host, second: directions; hostRadius (undefined = as if single), radius in rad; kelvin; light, 1 = the Sun from Earth }. */
export function pair(system, ms) {
    const t = TWINS[system.id], b = orbit(system, ms), sun = sunlight(ms), share = t.share ?? 0;
    const look = part => {
        const v = sun.map((s, i) => s*t.planet + b[i]*part), r = Math.hypot(...v);
        return [v.map(x => x/r), r];
    };
    const [host, hostDistance] = look(-share), [second, distance] = look(1 - share), size = 0.2666*RAD;
    return { host, second, hostRadius: t.radiusA && size*t.radiusA/hostDistance, radius: size*t.radius/distance, kelvin: t.kelvin,
             light: t.light/distance/distance };
}

/** Height of the host star that would light the sky as much as the second star does at the given height; both in degrees. */
export function glow(height, light) { return light > 0.1 ? -90 : equalHeight(height, light); }      // so bright: the two act as one, the host star
