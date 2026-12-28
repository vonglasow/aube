#!/bin/bash
# Fetch the chosen recordings from xeno-canto.org into raw/, one at a time,
# with a pause between them. Files already there are kept.
set -u
cd "$(dirname "$0")/.." && mkdir -p raw
total=$(wc -l < data/downloads.tsv | tr -d ' ') i=0 failed=0
while IFS=$'\t' read -r id url; do
  i=$((i + 1))
  if ls raw/"$id".* >/dev/null 2>&1; then continue; fi
  echo "$i/$total $id"
  if curl -fsSL --max-time 120 -o "raw/.part" "$url"; then mv raw/.part "raw/$id.${url##*.}"
  else echo "  échec : $url"; failed=$((failed + 1)); fi
  sleep 3
done < data/downloads.tsv
rm -f raw/.part
echo "Terminé. Échecs : $failed"
