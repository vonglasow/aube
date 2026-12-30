"""Find candidate recordings of frogs, insects and mammals on iNaturalist, through GBIF.

iNaturalist does not rate its sounds, so up to three candidates are kept per
species; tools/choose_extra.py picks one after the download.
Reads data/extra_species.json, writes data/extra.json and data/extra_downloads.tsv.
Places already in data/extra.json are kept as they are, so that their sounds
do not change; name a place on the command line to search it again.
"""
import json, re, sys, time
from collections import Counter

sys.dont_write_bytecode = True
from select_sounds import ROOT, box, combine, get, months, rate, song_months

INAT = "50c9509d-22c7-4a22-a47d-8c48425ef4a7"
CLASS = {"frog": 131, "insect": 216, "mammal": 359}
# Share-alike licences other than BY-NC-SA cannot be mixed with the birds.
LICENCES = re.compile(r"creativecommons\.org/(publicdomain/zero|licenses/(by|by-nc|by-nc-sa)/)")


def local_hour(record, utc):
    """Hour on the clock of the place. Some records give the time in UTC."""
    m = re.match(r"(\d\d):(\d\d)(?::\d\d(?:\.\d+)?)?(Z|[+-]\d\d:?\d\d)?", record.get("eventTime") or "")
    if not m or (m[1], m[2]) == ("00", "00"):
        return None
    return (int(m[1]) + (utc if m[3] in ("Z", "+00:00") else 0)) % 24


def hours(records, utc):
    count = Counter(local_hour(r, utc) for r in records)
    return [count[h] for h in range(24)]


def slow(**params):
    time.sleep(0.4)
    return get(**params)


def candidates(records):
    seen = set()
    for r in records:
        for m in r["media"]:
            url, lic = m.get("identifier") or "", m.get("license") or ""
            number = re.search(r"/sounds/(\d+)\.", url)
            if m.get("type") != "Sound" or not number or not LICENCES.search(lic) or r.get("recordedBy") in seen:
                continue
            seen.add(r.get("recordedBy"))  # one per author, for variety
            yield {"ref": f"IN{number[1]}", "url": url, "page": r["references"], "licence": lic,
                   "recordist": m.get("rightsHolder") or m.get("creator") or r.get("recordedBy"),
                   "date": r.get("eventDate")}


def main():
    names = json.loads((ROOT / "data/names.json").read_text())["places"]
    known = ROOT / "data/extra.json"
    out = json.loads(known.read_text()) if known.exists() else {}
    out = {k: v for k, v in out.items() if k not in sys.argv[1:]}
    for p in json.loads((ROOT / "data/places.json").read_text()):
        wanted = json.loads((ROOT / "data/extra_species.json").read_text()).get(p["id"], [])
        if not wanted or p["id"] in out:
            continue
        utc = names[p["id"]]["utc"]
        base = dict(datasetKey=INAT, mediaType="Sound", country=p["country"])
        sample = [r for m in range(1, 13) for r in slow(limit=200, month=m, **base)["results"]]
        effort_h = hours(sample, utc)
        effort_s = months(**base)
        effort_m = {g: months(taxonKey=CLASS[g], **box(p)) for g in {w["group"] for w in wanted}}
        out[p["id"]] = []
        for w in wanted:
            here = slow(scientificName=w["name"], limit=100, **{k: v for k, v in base.items() if k != "country"}, **box(p))["results"]
            wide = slow(scientificName=w["name"], limit=300, **base)["results"]
            seen = months(scientificName=w["name"], **box(p))
            h = hours(wide, utc)
            if w.get("diurnal"):  # a few records carry a wrong hour, and night effort is low enough to magnify them
                h = [n if 5 <= i <= 18 else 0 for i, n in enumerate(h)]
            picks = list(candidates(here))[:3]
            out[p["id"]].append({**w, "seen": sum(seen), "timed": sum(h),
                "month": combine(rate(seen, effort_m[w["group"]], 0.6, 0.05), rate(song_months(wide), effort_s, 0.8, 0.25)),
                "hour": rate(h, effort_h, 1.2, 1.0), "candidates": picks})
            s = out[p["id"]][-1]
            print(f"{w['name']:28} seen {s['seen']} timed {s['timed']} candidates {len(picks)}",
                  "month", s["month"].index(max(s["month"])) + 1, "hour", s["hour"].index(max(s["hour"])))
    rows = [f"{c['ref']}\t{c['url']}\n" for l in out.values() for s in l for c in s["candidates"]]
    known.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    (ROOT / "data/extra_downloads.tsv").write_text("".join(rows))


if __name__ == "__main__":
    main()
