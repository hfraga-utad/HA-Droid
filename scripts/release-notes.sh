#!/usr/bin/env bash
# Text für das Release: alle Versionen dieses Forks aus docs/CHANGELOG.md.
# Aufruf: scripts/release-notes.sh 0.1.107
set -euo pipefail
cd "$(dirname "$0")/.."
VERSION="$1"
REPO="${GITHUB_REPOSITORY:-hfraga-utad/HA-Droid}"

# Es gibt nur ein Release, deshalb stehen alle Versionen seit dem Fork darin, die neueste oben
NOTES="$(awk '/^## / { on = 1 } on' docs/CHANGELOG.md)"
echo "# Changes"
echo
if ! grep -qxF "## $VERSION" <<<"$NOTES"; then
  printf '## %s\n\n- Small internal changes.\n\n' "$VERSION"
fi
echo "$NOTES"
echo
echo "[Guide](https://github.com/$REPO/blob/main/docs/GUIDE.md) · [Where HA-Droid comes from](https://github.com/$REPO#where-it-comes-from)"
