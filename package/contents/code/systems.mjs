// Written by tools/make_skies.py. In the star frame: pos = place in light-years,
// vel = velocity in light-years per 1000 years, both relative to the Sun in the year 2000; kelvin = temperature.
export const SYSTEMS = [
    {"id": "sun", "name": "Sun", "pos": [0.0, 0.0, 0.0], "vel": [0.0, 0.0, 0.0], "kelvin": 5757},
    {"id": "alpha-centauri", "name": "Alpha Centauri (4 light-years)", "pos": [-1.615, -1.351, -3.773], "vel": [-0.02354, 0.08077, 0.08123], "kelvin": 5568},
    {"id": "barnards-star", "name": "Barnard's Star (6 light-years)", "pos": [-0.057, -5.943, 0.488], "vel": [-0.01942, 0.39196, 0.26841], "kelvin": 3691},
    {"id": "sirius", "name": "Sirius (9 light-years)", "pos": [-1.613, 8.078, -2.473], "vel": [0.03108, -0.03938, -0.03983], "kelvin": 10014},
    {"id": "epsilon-eridani", "name": "Epsilon Eridani (11 light-years)", "pos": [6.2, 8.298, -1.726], "vel": [0.07314, 0.01498, -0.00822], "kelvin": 5048},
    {"id": "61-cygni", "name": "61 Cygni (11 light-years)", "pos": [6.475, -6.097, 7.138], "vel": [-0.04893, 0.36238, 0.00242], "kelvin": 4583},
    {"id": "procyon", "name": "Procyon (11 light-years)", "pos": [-4.793, 10.359, 1.044], "vel": [0.03952, 0.00941, -0.05847], "kelvin": 6714},
    {"id": "tau-ceti", "name": "Tau Ceti (12 light-years)", "pos": [10.293, 5.024, -3.271], "vel": [0.0068, -0.10732, 0.06305], "kelvin": 5511},
    {"id": "altair", "name": "Altair (17 light-years)", "pos": [7.683, -14.636, 2.579], "vel": [-0.00367, 0.10067, 0.01748], "kelvin": 8004},
    {"id": "vega", "name": "Vega (25 light-years)", "pos": [3.133, -19.27, 15.687], "vel": [0.01553, 0.05655, 0.00193], "kelvin": 10138},
    {"id": "fomalhaut", "name": "Fomalhaut (25 light-years)", "pos": [21.039, -5.869, -12.419], "vel": [0.01829, 0.03653, -0.02745], "kelvin": 8615},
    {"id": "pollux", "name": "Pollux (34 light-years)", "pos": [-13.228, 26.729, 15.875], "vel": [0.08558, 0.05813, -0.001], "kelvin": 4764},
    {"id": "arcturus", "name": "Arcturus (37 light-years)", "pos": [-28.777, -19.35, 12.067], "vel": [-0.19261, 0.10504, -0.34162], "kelvin": 4234},
    {"id": "capella", "name": "Capella (43 light-years)", "pos": [5.586, 29.204, 30.789], "vel": [0.00625, 0.11609, -0.00831], "kelvin": 5296},
];
