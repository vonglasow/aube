#!/bin/bash
# Fetch the chosen recordings from xeno-canto.org and inaturalist.org into raw/, one at a time,
# with a pause between them. Files already there are kept. It waits when the network is down.
set -u
cd "$(dirname "$0")/.." && mkdir -p raw
total=$(cat data/downloads.tsv data/extra_downloads.tsv | wc -l | tr -d ' ') i=0 failed=0
while IFS=$'\t' read -r id url; do
  i=$((i + 1))
  if ls raw/"$id".* >/dev/null 2>&1; then continue; fi
  echo "$i/$total $id"
  until curl -sI --max-time 15 -o /dev/null "$(cut -d/ -f1-3 <<<"$url")/robots.txt"; do echo "  no network, next try in 20 s"; sleep 20; done
  if curl -fsSL --retry 2 --max-time 300 -o "raw/.part" "$url"; then mv raw/.part "raw/$id.$(ext="${url##*.}"; echo "${ext%%\?*}")"
  else echo "  failed: $url"; failed=$((failed + 1)); fi
  sleep 3
done < <(cat data/downloads.tsv data/extra_downloads.tsv)
rm -f raw/.part
echo "Done. Failures: $failed"
[ "$failed" -eq 0 ]
