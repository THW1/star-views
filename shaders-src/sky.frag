#version 440
// === CONTEXT ===
// Purpose:     Draw the stars of one system's sky and the Milky Way.
// Decisions:   Stars come from a data texture with one star per cell, so the cost does not depend on their
//              number. The cells form an octahedral map: one square image without the crowded poles of a
//              longitude/latitude grid.
//              25 directions around the pixel are looked up, because the dot of a bright star reaches over
//              several cells. They are combined with max(): some of them hit the same cell, a sum would
//              count that star twice.
//              The Milky Way is computed, not a photo: its place is real, its clouds are invented. It is the
//              same for every system; 50 light-years are nothing at that distance.
//              Daylight is one simple formula for scattered light, not a simulation: the colours of the sky follow
//              from the colour of the star, but its brightness is staged, as a screen cannot show the real range.
// Constraints: texelFetch and integer hashing need GLSL 330 / ES 300 (see build.sh).
// Invariants:  cell(), N and the byte layout must match tools/make_skies.py. STEP must stay below the
//              narrowest cell and REACH below 2*STEP, or parts of dots go missing (tests/test_sky.py).
//              Uniform names equal the QML properties in ui/StarView.qml.
// === END CONTEXT ===
layout(location = 0) in vec2 qt_TexCoord0;
layout(location = 0) out vec4 fragColor;
layout(std140, binding = 0) uniform buf {
    mat4 qt_Matrix;
    float qt_Opacity;
    vec4 camRight;      // w = tan(vertical fov / 2)
    vec4 camUp;         // w = aspect ratio
    vec4 camFwd;        // w = pixel height of the target
    vec4 options;       // x = 1: draw the stars, 0: the Milky Way only (ui/MovingStars.qml draws them)
                        // y = 1: host star in a dark sky, 2: with daylight; z = how well stars are seen (0..1)
                        // w = strength of the second star, 0 = none
    vec4 host;          // direction of the host star, w = radius of its disc (rad)
    vec4 hostLight;     // its colour, w = sine of its height above the horizon
    vec4 zenith;        // direction, w = how much the host star lights up the sky (0..1)
    vec4 twin;          // the second star, as host
    vec4 twinLight;     // as hostLight
    vec4 glow;          // x = how much the second star lights up the sky (0..1)
};
layout(binding = 1) uniform sampler2D skyTex;

const int N = 512;
const float STEP = 0.0027;      // rad, distance between the directions looked up
const float REACH = 1.5*STEP;   // largest radius of a dot

float sat(float x) { return clamp(x, 0.0, 1.0); }
vec2 flip(vec2 p) { return (1.0 - abs(p.yx)) * vec2(p.x < 0.0 ? -1.0 : 1.0, p.y < 0.0 ? -1.0 : 1.0); }

ivec2 cell(vec3 v) {
    v /= abs(v.x) + abs(v.y) + abs(v.z);
    vec2 p = v.z < 0.0 ? flip(v.xy) : v.xy;
    return clamp(ivec2((p*0.5 + 0.5)*float(N)), ivec2(0), ivec2(N - 1));
}
vec3 direction(vec2 uv) {
    vec2 p = uv*2.0 - 1.0; float z = 1.0 - abs(p.x) - abs(p.y);
    return normalize(vec3(z < 0.0 ? flip(p) : p, z));
}

vec3 star(vec3 dir, vec3 lookup, float pix) {
    ivec2 id = cell(lookup);
    vec3 s = texelFetch(skyTex, id, 0).rgb;                     // offset in the cell, magnitude
    if (s.z == 0.0) return vec3(0.0);
    float d = length(dir - direction((vec2(id) + s.xy)/float(N)));
    if (d > REACH) return vec3(0.0);
    float mag = 6.5 - 11.0*s.z;
    float r = max(pix*0.9, 0.0005)*(1.0 + 0.22*max(4.0 - mag, 0.0));
    float fade = 1.0 - d*d/(REACH*REACH);
    float ci = texelFetch(skyTex, id + ivec2(0, N), 0).r*2.4 - 0.4;     // colour index B-V
    vec3 tint = ci < 0.45 ? mix(vec3(0.55,0.68,1.0), vec3(1.0,0.97,0.92), sat((ci + 0.3)/0.75))
                          : mix(vec3(1.0,0.97,0.92), vec3(1.0,0.55,0.25), sat((ci - 0.45)/1.3));
    float light = pow(10.0, -0.2*(mag - 3.0));          // compressed: real brightness spans a factor of 10000
    return tint * light*(exp(-d*d/(r*r)) + 0.04*exp(-d*d/(6.0*r*r))) * fade*fade;
}

float hash(ivec3 p) {
    uvec3 q = uvec3(p + 32768)*uvec3(1597334673u, 3812015801u, 2798796415u);
    uint n = (q.x ^ q.y ^ q.z)*1597334673u;
    return float(n ^ (n >> 16))/4294967295.0;
}
float noise3(vec3 x) {
    ivec3 i = ivec3(floor(x)); vec3 f = fract(x); f = f*f*(3.0 - 2.0*f);
    ivec2 o = ivec2(0, 1);
    return mix(mix(mix(hash(i), hash(i + o.yxx), f.x), mix(hash(i + o.xyx), hash(i + o.yyx), f.x), f.y),
               mix(mix(hash(i + o.xxy), hash(i + o.yxy), f.x), mix(hash(i + o.xyy), hash(i + o.yyy), f.x), f.y), f.z);
}
vec3 milkyWay(vec3 e) {
    // Galactic axes in J2000: x to the centre, z to the north galactic pole
    vec3 g = vec3(dot(e, vec3(-0.0549,-0.8734,-0.4838)), dot(e, vec3(0.4941,-0.4448,0.7470)), dot(e, vec3(-0.8677,-0.1981,0.4560)));
    float n = noise3(g*6.0)*0.42 + noise3(g*14.0)*0.27 + noise3(g*33.0)*0.18 + noise3(g*80.0)*0.13;
    float band = exp(-pow(g.z/(0.13 + 0.09*sat(g.x)), 2.0))*(0.35 + 0.65*sat(0.5 + 0.5*g.x));
    float dust = smoothstep(0.40, 0.85, n + 0.22*exp(-pow(g.z/0.04, 2.0)));
    return vec3(0.0155,0.0165,0.0215)*band*(0.25 + 1.3*n)*(1.0 - 0.7*dust);
}

// ---------- host star ----------
// Path of light through the air, 1 = straight up (Kasten, Young)
float airmass(float s) { s = max(s, 0.0); return 1.0/(s + 0.50572*pow(96.07995 - degrees(acos(s)), -1.6364)); }

// Sky lit by a star; at, light and level as host, hostLight and zenith.w
vec3 daylight(vec3 dir, vec4 at, vec4 light, float level) {
    const vec3 blue = vec3(0.046, 0.108, 0.285);                        // scattered away on a straight way down
    float toHost = dot(dir, at.xyz), alt = degrees(asin(light.w)), up = max(dot(dir, zenith.xyz), 0.0);
    // Light that reaches the high air is hardly reddened, that near the ground is when the star is low
    vec3 arriving = light.rgb*exp(-blue*0.4*min(airmass(light.w), 3.0));
    arriving *= mix(vec3(0.62, 0.80, 1.12), vec3(1.0), smoothstep(-5.0, 12.0, alt));      // ozone: the blue hour
    vec3 c = arriving*(1.0 - exp(-blue*airmass(up)))*(0.85 + 0.55*toHost*toHost)*1.6;
    c *= mix(exp(-blue*0.55*min(airmass(up), 14.0)), vec3(1.0), smoothstep(-2.0, 14.0, alt));      // low star: red along the horizon
    // Haze: bright around the star, and a red to yellow band along the horizon on its side at sunrise and sunset
    vec3 flat_ = normalize(dir - zenith.xyz*dot(dir, zenith.xyz)), hostFlat = normalize(at.xyz - zenith.xyz*light.w);
    float side = 0.5 + 0.5*dot(flat_, hostFlat), low = exp(-up/0.13);
    c += arriving*(0.05*pow(max(toHost, 0.0), 12.0) + 0.16*pow(max(toHost, 0.0), 220.0));
    c += light.rgb*vec3(1.0, 0.36, 0.09)*1.5*low*side*side*side*exp(-pow((alt + 1.0)/6.5, 2.0));
    return c*level;
}

// The disc and the glare around it, as in a camera
// strength: 1 for the host star, less for a second one, whose glare is smaller and weaker
vec3 hostStar(vec3 dir, float pix, bool air, vec4 at, vec4 lit, float strength) {
    float d = 2.0*asin(min(1.0, 0.5*length(dir - at.xyz))), out_ = max(d - at.w, 0.0)/strength;
    float risen = air ? 1.0 : smoothstep(-at.w, at.w, lit.w);
    vec3 light = lit.rgb*(air ? exp(-vec3(0.06, 0.13, 0.30)*airmass(lit.w)*0.55) : vec3(1.0));
    light /= max(light.r, max(light.g, light.b));
    float glare = air ? 0.35*exp(-out_/0.012) + 0.10*exp(-out_/0.05) : 0.55*exp(-out_/0.006) + 0.10*exp(-out_/0.03) + 0.022*exp(-out_/0.12);
    glare *= sqrt(strength);
    return mix(vec3(1.0), light, 0.55)*3.0*smoothstep(pix, -pix, d - at.w)*risen + light*glare*risen;
}

void main() {
    vec2 q = (qt_TexCoord0*2.0 - 1.0)*camRight.w*vec2(camUp.w, -1.0);
    vec3 dir = normalize(camFwd.xyz + q.x*camRight.xyz + q.y*camUp.xyz);
    float pix = 2.0*camRight.w/camFwd.w;
    vec3 c = vec3(0.0);
    // At right angles to dir, not to the camera: the camera's axes would squeeze the pattern towards the corners
    vec3 e1 = normalize(cross(dir, camUp.xyz)), e2 = cross(e1, dir);
    if (options.x > 0.5) for (int i = -2; i <= 2; i++) for (int j = -2; j <= 2; j++)
        c = max(c, star(dir, dir + STEP*(float(i)*e1 + float(j)*e2), pix));
    c += milkyWay(dir) + vec3(0.0006, 0.0007, 0.0011);
    if (options.y > 0.5) {
        bool air = options.y > 1.5;
        vec3 light = hostStar(dir, pix, air, host, hostLight, 1.0);
        if (options.w > 0.0) light += hostStar(dir, pix, air, twin, twinLight, options.w);
        if (air) {
            light += daylight(dir, host, hostLight, zenith.w);
            if (glow.x > 0.0) light += daylight(dir, twin, twinLight, glow.x);
            light = 1.0 - exp(-1.35*light);         // soft limit for the bright sky
        }
        c = c*options.z + light;
    }
    c = pow(min(c, 1.0), vec3(1.0/2.2));
    // Dither: the dark glow would otherwise show steps
    c += (hash(ivec3(gl_FragCoord.xy, 7)) - 0.5)/255.0;
    fragColor = vec4(c, 1.0);
}
