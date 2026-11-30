#!/usr/bin/env bash
# Clean-room reproduction of the v6 deck's numbers.
#
# What it does, in a fresh directory and a fresh venv:
#   1. takes the exact LMS zip (--zip) or clones the public tag (--tag);
#   2. installs requirements and `dag_role3`;
#   3. runs `verify.sh full` — regenerates/validates every committed artifact;
#   4. runs `deck/check_v6_numbers.py` — checks the 32-slide deck against them.
#
# Usage:
#   ./clean_room_deck_check.sh --zip ~/Downloads/6조_v6_최종제출/Team6_v6_repro.zip
#   ./clean_room_deck_check.sh --tag v6.0.8
#   ./clean_room_deck_check.sh --zip Team6_v6_repro.zip --quick   # skip the ~6 min full tier
#
# The clean room is kept after the run so you can inspect it; the path is printed.
set -euo pipefail

TAG="v6.0.8"
ZIP=""
FULL=1
URL="https://github.com/cyracaid/rl-oversight-dag.git"

while [ $# -gt 0 ]; do
  case "$1" in
    --zip)   ZIP="${2:?--zip needs a path}"; shift 2 ;;
    --tag)   TAG="${2:?--tag needs a version}"; shift 2 ;;
    --quick) FULL=0; shift ;;
    -h|--help)
      sed -n '2,15p' "$0" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

WORK="$(mktemp -d "${TMPDIR:-/tmp}/v6-cleanroom.XXXXXX")"
REPO="$WORK/repo"
echo "clean room: $WORK"

if [ -n "$ZIP" ]; then
  [ -f "$ZIP" ] || { echo "zip not found: $ZIP" >&2; exit 2; }
  mkdir -p "$REPO"
  echo "unzipping $ZIP"
  unzip -q "$ZIP" -d "$REPO"
else
  echo "cloning $URL at $TAG"
  git clone --depth 1 --branch "$TAG" "$URL" "$REPO"
fi

cd "$REPO"
[ -f deck/check_v6_numbers.py ] || { echo "checker missing from the bundle" >&2; exit 2; }

python3 -m venv .venv
# shellcheck disable=SC1091
. .venv/bin/activate
python -m pip install --upgrade pip >/dev/null
echo "installing requirements (torch is the slow one)…"
pip install -r requirements.txt
pip install -e "role3 improvement" >/dev/null

echo
echo "=== quick tier"
./verify.sh quick

if [ "$FULL" = 1 ]; then
  echo
  echo "=== full tier (regenerates/validates the committed artifacts)"
  ./verify.sh full
else
  echo
  echo "WARNING: --quick skips the full tier; the deck checker will read the committed"
  echo "CSVs without re-proving that they regenerate."
fi

echo
echo "=== deck number check"
python3 deck/check_v6_numbers.py

echo
echo "PASS: clean room finished"
echo "clean room kept at: $WORK"
echo "deck:               $REPO/deck/6team_final_deck_v6.pptx"
