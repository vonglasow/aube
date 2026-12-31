"""List the species of a place that have usable recordings, best known first.

Birds come from xeno-canto, frogs, insects and mammals from iNaturalist, both
through GBIF. Writes one file per place in the folder given on the command line.
Usage: find_species.py <output folder> <place id>...
"""
import json, pathlib, sys, time
from collections import Counter, defaultdict

sys.dont_write_bytecode = True
import select_extra as X
import select_sounds as S

# Echolocation is recorded with special devices and cannot be heard; people,
# pets and farm animals are not the voice of a place.
SKIP_FAMILY = {"Hominidae", "Vespertilionidae", "Rhinolophidae", "Hipposideridae", "Molossidae", "Miniopteridae",
               "Phyllostomidae", "Emballonuridae", "Mormoopidae", "Noctilionidae", "Megadermatidae", "Nycteridae"}
SKIP = {"Canis lupus", "Canis familiaris", "Felis catus", "Bos taurus", "Ovis aries", "Capra hircus", "Equus caballus",
        "Equus asinus", "Sus domesticus", "Homo sapiens", "Bubalus bubalis"}


# Insects that sing. Bees, butterflies and beetles are recorded too, but by their wings.
SINGERS = {"Cicadidae", "Gryllidae", "Tettigoniidae", "Gryllotalpidae", "Trigonidiidae", "Oecanthidae", "Phalangopsidae", "Mogoplistidae"}


def pages(top, **params):
    out = []
    for offset in range(0, top, 300):
        r = S.get(limit=300, offset=offset, mediaType="Sound", **params)
        out += r["results"]
        time.sleep(0.3)
        if r["endOfRecords"]:
            break
    return out


def birds(place):
    by = defaultdict(list)
    for r in pages(1500, datasetKey=S.XC, taxonKey=S.AVES, **S.box(place)):
        if r.get("species") and r["species"] == " ".join((r.get("scientificName") or "").split()[:2]):
            by[r["species"]].append(r)
    facet = S.get(limit=0, facet="speciesKey", facetLimit=600, taxonKey=S.AVES, **S.box(place))["facets"]
    present = {str(c["name"]): c["count"] for f in facet for c in f["counts"]}
    out = []
    for name, records in by.items():
        good = list(S.candidates(records))
        songs = [c for c in good if "song" in c["kind"] or "call" in c["kind"]]
        if songs:
            night = sum((r.get("eventTime") or "12")[:2] in ("20", "21", "22", "23", "00", "01", "02", "03") for r in records)
            out.append({"name": name, "group": "bird", "family": records[0].get("family"), "records": len(records),
                        "present": present.get(str(records[0].get("speciesKey")), 0), "good": len(songs), "night": round(night / len(records), 2)})
    # xeno-canto alone favours rarities, so weigh by how often the bird is seen there
    return sorted(out, key=lambda s: -(s["records"] * s["present"]) ** 0.5)[:60]


def others(place, group):
    by = defaultdict(list)
    for r in pages(600, datasetKey=X.INAT, taxonKey=X.CLASS[group], **S.box(place)):
        if group == "insect" and r.get("family") not in SINGERS:
            continue
        if r.get("species") and r.get("family") not in SKIP_FAMILY and r["species"] not in SKIP:
            by[r["species"]].append(r)
    out = [{"name": n, "group": group, "family": l[0].get("family"), "records": len(l), "good": len(list(X.candidates(l)))}
           for n, l in by.items()]
    return sorted((s for s in out if s["good"]), key=lambda s: -s["records"])[:12]


if __name__ == "__main__":
    folder = pathlib.Path(sys.argv[1])
    places = {p["id"]: p for p in json.loads((S.ROOT / "data/places.json").read_text())}
    for pid in sys.argv[2:]:
        p = places[pid]
        found = {"bird": birds(p) if not p.get("species") else [], **{g: others(p, g) for g in X.CLASS}}
        (folder / f"{pid}.json").write_text(json.dumps(found, ensure_ascii=False, indent=1))
        print(pid, {g: len(l) for g, l in found.items()}, flush=True)
