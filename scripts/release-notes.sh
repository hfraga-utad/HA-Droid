#!/usr/bin/env bash
# Text für das Release: nur der Abschnitt dieser Version aus docs/NEUIGKEITEN.md.
# Aufruf: scripts/release-notes.sh 0.1.107
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="$1"
REPO="${GITHUB_REPOSITORY:-DrSilv/HA-Pocket}"

NOTES="$(awk -v v="## $VERSION" '$0 == v { on = 1; next } /^## / { on = 0 } on' docs/NEUIGKEITEN.md | sed '/./,$!d')"
echo "## What's new in $VERSION"
echo
echo "${NOTES:-Small internal changes.}"
echo
echo "[All versions](https://github.com/$REPO/blob/main/docs/NEUIGKEITEN.md) · Guide: [English](https://github.com/$REPO/blob/main/docs/GUIDE.en.md), [deutsch](https://github.com/$REPO/blob/main/docs/ANLEITUNG.md)"
