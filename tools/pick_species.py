"""Pick a varied set of voices for each place, and name them in French and English.

Reads the files of tools/find_species.py. Updates data/places.json (birds),
data/extra_species.json (other animals) and data/names.json (from Wikidata).
Places that already have a list keep it.
Usage: pick_species.py <folder of find_species.py>
"""
import json, pathlib, sys, time, urllib.parse, urllib.request

R = pathlib.Path(__file__).resolve().parent.parent
LIMIT = {"frog": 3, "insect": 3, "mammal": 2}


USED = set()


def spread(species, limit, key):
    """The best known first, one per family (or genus). Species not yet heard elsewhere come before the others."""
    seen, out = set(), []
    for s in sorted(species[:15], key=lambda s: s["name"] in USED) + species[15:]:
        if key(s) not in seen and len(out) < limit:
            seen.add(key(s))
            out.append(s)
    return out


def pick_birds(found):
    solid = [s for s in found if s["good"] >= 2] or found
    night = spread([s for s in solid if s["night"] >= 0.4], 2, lambda s: s["family"])
    day = spread([s for s in solid if s not in night and s["family"] not in {n["family"] for n in night}], 7 - len(night),
                 lambda s: s["family"])
    chosen = day + night
    return chosen + [s for s in found if s not in chosen][:7 - len(chosen)]


def wikidata(names):
    out = {}
    for i in range(0, len(names), 60):
        values = " ".join(json.dumps(n) for n in names[i:i + 60])
        q = f"""SELECT ?n ?fr ?en ?cfr ?cen WHERE {{ VALUES ?n {{ {values} }} ?t wdt:P225 ?n.
          OPTIONAL {{ ?t rdfs:label ?fr FILTER(LANG(?fr)="fr") }} OPTIONAL {{ ?t rdfs:label ?en FILTER(LANG(?en)="en") }}
          OPTIONAL {{ ?t wdt:P1843 ?cfr FILTER(LANG(?cfr)="fr") }} OPTIONAL {{ ?t wdt:P1843 ?cen FILTER(LANG(?cen)="en") }} }}"""
        req = urllib.request.Request("https://query.wikidata.org/sparql", urllib.parse.urlencode({"query": q}).encode(),
                                     {"Accept": "application/sparql-results+json", "User-Agent": "aube-build/1.0"})
        for b in json.load(urllib.request.urlopen(req, timeout=60))["results"]["bindings"]:
            v = {k: x["value"] for k, x in b.items()}
            n = v["n"]
            named = lambda *keys: next((v[k] for k in keys if v.get(k) and v[k].lower() != n.lower()), None)
            old = out.get(n, [None, None])
            out[n] = [old[0] or named("cfr", "fr"), old[1] or named("cen", "en")]
        time.sleep(1)
    return out


if __name__ == "__main__":
    places = json.loads((R / "data/places.json").read_text())
    extra = json.loads((R / "data/extra_species.json").read_text())
    names = json.loads((R / "data/names.json").read_text())
    for p in places:
        f = pathlib.Path(sys.argv[1]) / f"{p['id']}.json"
        if not f.exists():
            continue
        found = json.loads(f.read_text())
        if not p["species"]:
            p["species"] = [s["name"] for s in pick_birds(found["bird"])]
            USED.update(p["species"])
        if p["id"] not in extra:
            chosen = [s for g, n in LIMIT.items() for s in spread(found[g], n, lambda s: s["name"].split()[0])]
            if chosen:
                extra[p["id"]] = [{"name": s["name"], "group": s["group"]} for s in chosen]
                USED.update(s["name"] for s in chosen)
    wanted = sorted({n for p in places for n in p["species"]} | {s["name"] for l in extra.values() for s in l})
    missing = [n for n in wanted if n not in names["species"]]
    got = wikidata(missing)
    for n in missing:
        fr, en = got.get(n, [None, None])
        up = lambda t: t[0].upper() + t[1:] if t else None
        names["species"][n] = [up(fr) or up(en) or n, up(en) or n]
    (R / "data/places.json").write_text("[\n" + ",\n".join(" " + json.dumps(p, ensure_ascii=False) for p in places) + "\n]\n")
    (R / "data/extra_species.json").write_text("{\n" + ",\n".join(
        f' "{k}": [\n' + ",\n".join("  " + json.dumps(s) for s in l) + "\n ]" for k, l in extra.items()) + "\n}\n")
    (R / "data/names.json").write_text(json.dumps(names, ensure_ascii=False, indent=1))
    for p in places:
        print("==", p["id"])
        for n in p["species"] + [s["name"] for s in extra.get(p["id"], [])]:
            if n in missing:
                print("  ", n, "|", *names["species"][n], sep=" ; ")
