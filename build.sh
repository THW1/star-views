#!/usr/bin/env bash
# === CONTEXT ===
# Purpose:     Compile the shader into package/contents/shaders.
# Constraints: Needs qsb (Fedora: dnf provides "*/qsb*") or pyside6-qsb. Only needed after shader edits;
#              the repository already contains the compiled file.
# === END CONTEXT ===
set -euo pipefail
cd "$(dirname "$0")"
QSB=${QSB:-$(command -v qsb || command -v qsb-qt6 || command -v pyside6-qsb)}
"$QSB" --glsl "300 es,330" -o package/contents/shaders/sky.frag.qsb shaders-src/sky.frag
