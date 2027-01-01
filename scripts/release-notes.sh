#!/usr/bin/env bash
# Text für das Release: alle Versionen dieses Forks aus docs/NEUIGKEITEN.md.
# Aufruf: scripts/release-notes.sh 0.1.107
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="$1"
REPO="${GITHUB_REPOSITORY:-DrSilv/HA-Pocket}"

# Es gibt nur ein Release, deshalb stehen alle Versionen seit dem Fork darin, die neueste oben
NOTES="$(awk '/^## / { on = 1 } on' docs/NEUIGKEITEN.md)"
echo "# Changes since the fork"
echo
if ! grep -qxF "## $VERSION" <<<"$NOTES"; then
  printf '## %s\n\n- Small internal changes.\n\n' "$VERSION"
fi
echo "$NOTES"
echo
echo "Based on [HA-Pocket by DrSilv](https://github.com/DrSilv/HA-Pocket) · Guide: [English](https://github.com/$REPO/blob/main/docs/GUIDE.en.md), [deutsch](https://github.com/$REPO/blob/main/docs/ANLEITUNG.md)"
