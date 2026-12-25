// Written by tools/make_skies.py. pos = place in light-years, sun = direction of
// our Sun, both in the star frame.
export const SYSTEMS = [
    {"id": "sun", "name": "Sun", "pos": [0.0, 0.0, 0.0]},
    {"id": "alpha-centauri", "name": "Alpha Centauri (4 light-years)", "pos": [-1.615, -1.351, -3.773], "sun": [0.373747, 0.312727, 0.873221]},
    {"id": "barnards-star", "name": "Barnard's Star (6 light-years)", "pos": [-0.057, -5.943, 0.488], "sun": [0.009531, 0.996601, -0.081822]},
    {"id": "sirius", "name": "Sirius (9 light-years)", "pos": [-1.613, 8.078, -2.473], "sun": [0.187481, -0.939228, 0.28758]},
    {"id": "epsilon-eridani", "name": "Epsilon Eridani (11 light-years)", "pos": [6.2, 8.298, -1.726], "sun": [-0.59043, -0.790183, 0.164329]},
    {"id": "61-cygni", "name": "61 Cygni (11 light-years)", "pos": [6.475, -6.097, 7.138], "sun": [-0.567788, 0.534646, -0.625916]},
    {"id": "procyon", "name": "Procyon (11 light-years)", "pos": [-4.793, 10.359, 1.044], "sun": [0.418137, -0.903803, -0.091111]},
    {"id": "tau-ceti", "name": "Tau Ceti (12 light-years)", "pos": [10.293, 5.024, -3.271], "sun": [-0.86412, -0.42178, 0.274588]},
    {"id": "altair", "name": "Altair (17 light-years)", "pos": [7.683, -14.636, 2.579], "sun": [-0.459202, 0.874855, -0.154148]},
    {"id": "vega", "name": "Vega (25 light-years)", "pos": [3.133, -19.27, 15.687], "sun": [-0.125089, 0.769422, -0.626372]},
    {"id": "fomalhaut", "name": "Fomalhaut (25 light-years)", "pos": [21.039, -5.869, -12.419], "sun": [-0.837332, 0.233602, 0.494273]},
    {"id": "pollux", "name": "Pollux (34 light-years)", "pos": [-13.228, 26.729, 15.875], "sun": [0.391537, -0.791148, -0.469877]},
    {"id": "arcturus", "name": "Arcturus (37 light-years)", "pos": [-28.777, -19.35, 12.067], "sun": [0.783738, 0.52701, -0.328657]},
    {"id": "capella", "name": "Capella (43 light-years)", "pos": [5.586, 29.204, 30.789], "sun": [-0.130501, -0.682302, -0.719328]},
];
