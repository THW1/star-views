#!/usr/bin/env bash
# === CONTEXT ===
# Purpose:     Download the star catalogue and the constellation figures, and rebuild the sky images, the star
#              list of the map, the stars of the time-lapse and the constellation lines. Only needed after adding a system.
# Decisions:   The "reduced_m10" part of AT-HYG (28 MB) instead of the full catalogue (200 MB): it holds every
#              star that is visible from any system within 50 light-years.
#              Pinned commit, so that a change upstream cannot alter the result.
# Constraints: Needs git, python3 with numpy and Pillow, and network access.
# Related:     calls make_skies.py, make_volume.py, make_motion.py and make_constellations.py in tools
# === END CONTEXT ===
set -euo pipefail
cd "$(dirname "$0")"
fetch() {   # directory, file, url, commit
    if [ -f "$1/$2" ]; then return; fi
    git init -q "$1"
    git -C "$1" sparse-checkout set --no-cone "/$2"
    git -C "$1" config remote.origin.url "$3"
    git -C "$1" config remote.origin.promisor true
    git -C "$1" fetch -q --depth 1 --filter=blob:none origin "$4"
    git -C "$1" checkout -q FETCH_HEAD
}
stars=data/subsets/athyg_32_reduced_m10.csv.gz figures=skycultures/modern/index.json
fetch .cache/athyg $stars https://github.com/astronexus/ATHYG-Database 650346e2bc57f664eb411bc5f44ffd94b8006af2
fetch .cache/stellarium $figures https://github.com/Stellarium/stellarium 735d4eea49745f2ec0c5067f152a3a07a2040c86
python3 tools/make_skies.py .cache/athyg/$stars package/contents
python3 tools/make_volume.py .cache/athyg/$stars package/contents
python3 tools/make_motion.py .cache/athyg/$stars package/contents
python3 tools/make_constellations.py .cache/athyg/$stars .cache/stellarium/$figures package/contents
