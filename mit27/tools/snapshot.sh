#!/usr/bin/env bash
# Copy a bot package under a new package name (Battlecode loads a bot by package name, so comparing
# two commits or adding a test fixture needs a renamed copy). Usage:
#   tools/snapshot.sh SRC_DIR DST_PACKAGE [OVERLAY_DIR]
# Writes scaffold/src/DST_PACKAGE; files in OVERLAY_DIR (same package name DST_PACKAGE) replace copies.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$1"; DST="$2"; OVL="${3:-}"
SRCPKG="$(basename "$SRC")"
OUT="$ROOT/scaffold/src/$DST"
rm -rf "$OUT"; mkdir -p "$OUT"
for f in "$SRC"/*.java; do
  sed -e "s/^package $SRCPKG;/package $DST;/" "$f" > "$OUT/$(basename "$f")"
done
if [ -n "$OVL" ]; then cp "$OVL"/*.java "$OUT/"; fi
missing="$(grep -L "^package $DST;" "$OUT"/*.java || true)"
if [ -n "$missing" ]; then echo "package rename failed: $missing" >&2; exit 1; fi
echo "$OUT"
