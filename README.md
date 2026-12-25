# Star Views 0.10

Plasma 6 wallpaper that also serves as lock screen. Two views, both turning once a day: the naked-eye night sky as seen
from nearby star systems, and a map of the stars around the Sun. Sister project of [Solar Views](https://github.com/THW1/solar-views).

![The sky of Alpha Centauri with our Sun in Cassiopeia](examples/alpha-centauri.jpg)

![The constellations in the sky of Arcturus](examples/arcturus-constellations.jpg)

![The Big Dipper 99,000 years ago, today and in 99,000 years](examples/big-dipper-time-lapse.jpg)

![The host star with daylight or in a dark sky, for several systems](examples/host-star.jpg)

![Second suns at Alpha Centauri and Capella](examples/second-suns.jpg)

![Map of the stars within 100 light-years](examples/map-100.jpg)

![The same map, four times closer to the Sun](examples/map-100-zoom4.jpg)

![And in 50,000 years](examples/map-in-50000-years.jpg)

## Install

    git clone https://github.com/THW1/star-views && cd star-views
    kpackagetool6 -t Plasma/Wallpaper -i package       # update: -u instead of -i

The star data are already included, so nothing is downloaded or built here (see "Star data").

- **Background:** right-click the desktop > Desktop and Wallpaper > Wallpaper type "Star Views"
- **Screensaver:** System Settings > Screen Locking > Appearance, same wallpaper type. It has its own settings.
- **Test the lock screen safely:** `/usr/libexec/kscreenlocker_greet --testing`
- **Remove:** `kpackagetool6 -t Plasma/Wallpaper -r io.github.thw1.starviews`

If the picture does not change after an update: `systemctl --user restart plasma-plasmashell`.

## Settings: night sky

| Setting | Meaning |
|---|---|
| Sky seen from | Sun (the real sky above you), Alpha Centauri, Barnard's Star, Sirius, Epsilon Eridani, 61 Cygni, Procyon, Tau Ceti, Altair, Vega, Fomalhaut, Pollux, Arcturus, Capella; or a tour through all |
| Next system every | Tour only: 1-1440 minutes. It follows the clock, so all monitors and the lock screen show the same sky |
| Show its name | Tour only: name in the lower left corner |
| Looking | North (stars circle the pole), east, south, west, or at our Sun: it stays in the centre and the sky turns around it. Own direction: any compass direction, and the centre 32 to 90 degrees up |
| Time | Now; shifted by up to 366 days and 23 hours, and running on from there; or standing still at a date and time of your choice, which needs next to no computing time. It moves only the sky: tour and time-lapse keep to the real clock |
| Latitude, longitude | Your place; the hypothetical planet uses the same latitude and Earth's axis |
| Host star | Not shown by default, the sky is always dark. Or it rises and sets at the times of your own Sun, either in a dark sky, as on a world without air, or with daylight and twilight, which hide the stars by day |
| Second star | Only with a host star, and not shown by default. For Alpha Centauri, Sirius, 61 Cygni, Procyon and Capella. The night stays dark, or, as a further step and only with daylight, the second star lights it up |
| Time-lapse | Off by default. The stars move: each run goes from 10,000, 50,000 or 100,000 years ago to as many years ahead and takes 1, 4 or 24 hours. Today is in the middle, with 24 hours at noon. The 1-hour run needs clearly more computing time than the others |
| Constellations | Off by default. The figures known on Earth, with or without names: undistorted in the Sun's sky, stretched out of shape elsewhere because their stars are at very different distances. Lines longer than 30 degrees are fainter |
| Show where our Sun is | Ring and label; off = plain sky. Lines below it tell where our Sun, the host star and the second star are, and whether they are in the picture |

At 54 degrees north the Sun never sets in the sky of Alpha Centauri (look north; it is above the picture for some hours)
and never rises in those of 61 Cygni, Vega and Capella. To find it, read the line "Our Sun is" in the settings, or look
at our Sun: that view ignores the horizon, so it always works.

The picture of Alpha Centauri B above: sky seen from Alpha Centauri, looking south, time standing still at 2026-06-21 00:00,
host star "dark sky" and second star "the night stays dark"; or "daylight" and "lights up the night".

## Settings: star map

| Setting | Meaning |
|---|---|
| Radius | 50, 100 or 200 light-years. At 200 only the 4,000 most luminous of the stars are drawn |
| Zoom towards the Sun | Whole map, 2x, 4x, 8x. The camera moves closer; the rest of the map stays behind the near stars, and what lies behind the camera is left out |
| Turns per day | 1-12. More turns need more redraws: 12 cost about ten times the computing time of 1 |
| Time-lapse | Off by default; the same setting as for the night sky, see there. The stars move past the Sun, which stays in the centre |
| Show where our Sun is | Ring and name in the centre |
| Distance rings | Circles around the Sun in the plane of the galaxy, and the direction of the galactic centre |
| Grid | Square grid in the same plane |
| Stems | From the 80 most luminous stars to the plane: blue = star above it (galactic north), orange = below |
| Names | Of the most luminous and the nearest stars, where there is room; when zoomed in, of more of the near ones |
| Plain map | Hides all of these at once |

Larger dots are more luminous or closer to the viewer; stars at the back are dimmer.

## What is real, what is not

Night sky:

- Real: directions, brightness and colours of about 8,800 stars per sky, computed from measured distances.
- The sky turns in 23 h 56 min, as on Earth, so the stars at a given hour change over the year.
- Close pairs and crowded groups are partly merged (cells of 0.2 to 0.6 degrees): the light is added up. This affects
  about 3 % of the stars.
- Time-lapse: real velocities, in straight lines. Stars without a measured speed towards or away from us (about 1 % of the
  visible ones) move only sideways, six stand still. The axis of the hypothetical planet stays fixed; Earth's own swings
  round once in about 26,000 years. The Milky Way does not change.
- Host star: it stands where our Sun is in your sky. The planet is as far away as needed to get as much light as Earth, so the
  size of the disc depends only on the temperature: 0.17 degrees for Vega, 1.3 for Barnard's Star, 0.5 for our Sun. The
  temperature is estimated from the colour; red dwarfs come out up to 15 % too hot and therefore somewhat small.
- Daylight: the sky's colour follows from that of the star (deep blue at Sirius, pale grey-green at Barnard's Star), its
  brightness is staged. No clouds, no landscape. The view at our Sun has no daylight.
- Second stars: real orbits at the date of the sky; the time-lapse does not move them. The planet circles the brighter star, at Capella both.
  Alpha Centauri B is now as bright as about 500 full Moons and turns the night into a dim day; Capella shows two suns up to
  3.5 degrees apart; the others are points of about half to one and a half full Moons. How bright they look is staged. At 54
  degrees north 61 Cygni B does not rise at present.
- Constellation lines to the host star are missing: from Vega, Lyra has no Vega.
- Left out: the host star and its companions within 0.1 light-years (unless switched on), planets, dimming by dust between the systems.
- Uncertain: how bright companions further out than that are, for example in the sky of Capella.
- Brightness is compressed, otherwise only a few stars would be visible on a monitor.
- The Milky Way is in the right place, but its clouds are invented.

Star map:

- Real: positions, luminosity and colours of 3,518 stars and systems within 100 light-years. Stars closer together than
  half a light-year are one dot.
- Incomplete: many faint red dwarfs are missing, the more the further out. The middle therefore looks denser than it is.
- The slow turn is only for show.
- Time-lapse: real velocities in straight lines, relative to the Sun. Stars that leave the map fade out at its edge, others
  come in. Of the faint ones fewer are known further out, so the map loses up to 4 % of its stars towards the ends of a run.
  About one star in seven has no measured speed towards or away from us and moves only sideways.

## Star data

`./make_skies.sh` builds the sky images, the star list of the map and the constellation lines. You need it only to add a system or to check the images; the plugin itself
never goes online.

1. It downloads one file of the AT-HYG star catalogue (28 MB) and one of Stellarium (0.2 MB), both in a fixed version,
   from GitHub into `.cache`.
2. `tools/make_skies.py` works out which stars are visible from each system, where and how bright.
3. It writes one image per system to `package/contents/images` and the list of systems to
   `package/contents/code/systems.mjs`.
4. `tools/make_volume.py` writes the stars of the map to `package/contents/code/stars.mjs`.
5. `tools/make_motion.py` writes the moving stars of the time-lapse to `package/contents/code/moving.mjs`.
6. `tools/make_constellations.py` writes the figures to `package/contents/code/constellations.mjs`.

It needs git, python3-numpy and python3-pillow. To add a system, first add a line to `SYSTEMS` in
`tools/make_skies.py` (id, name, name in the catalogue's `proper` column or number in its `gl` column). The catalogue file holds every AT-HYG star
that is visible from any system up to 50 light-years away. Afterwards update the plugin with `kpackagetool6 ... -u`.

## Development

    ./build.sh                                    # after editing shaders-src/
    python3 tests/test_sky.py                     # needs PySide6; without a GPU see its header
    python3 tests/test_volume.py
    python3 tests/test_figures.py
    python3 tests/test_motion.py
    python3 tests/test_host.py
    python3 tests/render.py out.png 1920x1080 vega south 2026-12-25T23:00
    python3 tests/render.py out.png 1920x1080 map 100 2026-12-25T23:00 grid 4 lapse:50000

## Licence

- **Code:** [MIT](LICENSE).
- **Star data:** the sky images in `package/contents/images`, `systems.mjs`, `stars.mjs`, `moving.mjs` and
  `constellations.mjs` in `package/contents/code` and the pictures in `examples` are under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), not MIT. The stars are derived from the
  [AT-HYG database](https://github.com/astronexus/ATHYG-Database) v3.2 by David Nash, the constellation figures from
  [Stellarium](https://github.com/Stellarium/stellarium) (sky culture "modern", by Stellarium's team). Gaia data in
  AT-HYG: credit ESA/Gaia/DPAC. Read the note on commercial use in [CREDITS](package/contents/images/CREDITS).
