#!/usr/bin/env bash
# === CONTEXT ===
# Purpose:     Download the star catalogue and rebuild the sky images and the star list of the map. Only needed
#              after adding a system.
# Decisions:   The "reduced_m10" part of AT-HYG (28 MB) instead of the full catalogue (200 MB): it holds every
#              star that is visible from any system within 50 light-years.
#              Pinned commit, so that a change upstream cannot alter the result.
# Constraints: Needs git, python3 with numpy and Pillow, and network access.
# Related:     calls tools/make_skies.py and tools/make_volume.py
# === END CONTEXT ===
set -euo pipefail
cd "$(dirname "$0")"
dir=.cache/athyg file=data/subsets/athyg_32_reduced_m10.csv.gz
if [ ! -f "$dir/$file" ]; then
    git init -q "$dir"
    git -C "$dir" sparse-checkout set --no-cone "/$file"
    git -C "$dir" config remote.origin.url https://github.com/astronexus/ATHYG-Database
    git -C "$dir" config remote.origin.promisor true
    git -C "$dir" fetch -q --depth 1 --filter=blob:none origin 650346e2bc57f664eb411bc5f44ffd94b8006af2
    git -C "$dir" checkout -q FETCH_HEAD
fi
python3 tools/make_skies.py "$dir/$file" package/contents
python3 tools/make_volume.py "$dir/$file" package/contents
