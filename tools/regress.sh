#!/usr/bin/env bash
# Run the checker on every report in a private test collection and compare with the reviewed output.
#   tools/regress.sh [--update] [collection dir]     (default: ../apa7-corpus, next to this repo)
# Student reports never go in this public repo; see the collection's README.
set -uo pipefail
cd "$(dirname "$0")/.."
update=0; [[ "${1:-}" == --update ]] && { update=1; shift; }
C=${1:-../apa7-corpus}
[[ -d "$C" ]] || { echo "No test collection at $C"; exit 2; }
mkdir -p "$C/expected"
changed=0
for f in "$C"/*.pdf "$C"/*.docx; do
  [[ -e "$f" ]] || continue
  name=$(basename "$f"); exp="$C/expected/$name.txt"
  if [[ "$f" == *.docx ]]; then tool=tools/docxcheck.py; else tool=tools/apa7check.py; fi
  out=$(APA7_OFFLINE=1 python3 "$tool" "$f" 2>&1)
  if (( update )); then printf '%s\n' "$out" > "$exp"; echo "saved   $name"; continue; fi
  if [[ ! -f "$exp" ]]; then echo "NEW     $name (run --update, then review expected/$name.txt)"; changed=1; continue; fi
  if d=$(diff <(cat "$exp") <(printf '%s\n' "$out")); then echo "same    $name"
  else echo "CHANGED $name"; sed 's/^/    /' <<<"$d"; changed=1; fi
done
exit $changed
