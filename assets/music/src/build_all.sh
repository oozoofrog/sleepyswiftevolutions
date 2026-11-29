#!/usr/bin/env bash
set -euo pipefail
# Run from repo root (/Volumes/eyedisk/develop/content/swift-evolutions)
REPO_ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
MUSIC_DIR="$REPO_ROOT/assets/music"
TMP_BUILD="/Volumes/eyedisk/tmp/music-build"
mkdir -p "$TMP_BUILD" 2>/dev/null || TMP_BUILD="${TMPDIR:-/tmp}/swift-evo-music-build"
mkdir -p "$TMP_BUILD"

echo "[check] Preserving existing tracks (evening-keys.m4a, quiet-pulse.m4a)..."
for keep in evening-keys.m4a quiet-pulse.m4a; do
  if [[ -f "$MUSIC_DIR/$keep" ]]; then
    echo "  found & untouched: $MUSIC_DIR/$keep"
  fi
done

TRACKS=(
  midnight-typecheck
  sleepy-protocol
  lunar-concurrency
  tokyo-syntax
  harbor-refactor
  neon-proposal
  evening-keys-2
  quiet-pulse-2
  deep-commit
  low-tide-loop
  warm-compile
)

for t in "${TRACKS[@]}"; do
  if [[ -f "$MUSIC_DIR/src/$t/compose.py" ]]; then python3 "$MUSIC_DIR/src/$t/compose.py"; fi
  python3 "$MUSIC_DIR/src/$t/render.py"
done

echo "[done] All loops rendered to $MUSIC_DIR/*.flac"
