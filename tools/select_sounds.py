"""Choose one recording per species and compute when each species is heard.

Reads the public GBIF API only. Writes data/selection.json.
Places already there with the same species are kept, so that their sounds do not
change; name a place on the command line to search it again.
"""
import json, math, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parent.parent
XC = "b1047888-ae52-4179-9dd5-5448ea342a24"
API = "https://api.gbif.org/v1/occurrence/search?"
OK_LICENCES = re.compile(r"creativecommons\.org/(publicdomain/zero|licenses/(by|by-sa|by-nc|by-nc-sa)/)")
AVES = 212


def get(**params):
    url = API + urllib.parse.urlencode(params, doseq=True)
    for attempt in range(7):
        try:
            with urllib.request.urlopen(url, timeout=45) as r:
                return json.load(r)
        except (urllib.error.URLError, TimeoutError):
            if attempt == 6:
                raise
            time.sleep(2 ** attempt)


def box(place):
    a, b, c, d = place["box"]
    return {"decimalLatitude": f"{a},{b}", "decimalLongitude": f"{c},{d}"}


def around(place):
    """Countries whose recordings tell the hours: "wide" replaces a country with too few of them."""
    return place.get("wide", place["country"])


def months(**params):
    facets = get(limit=0, facet="month", facetLimit=12, **params)["facets"]
    counts = {int(c["name"]): c["count"] for f in facets for c in f["counts"]}
    return [counts.get(m, 0) for m in range(1, 13)]


def hours(records):
    count = Counter()
    for r in records:
        m = re.match(r"(\d\d):(\d\d)", r.get("eventTime") or "")
        if m and (m[1], m[2]) != ("00", "00"):
            count[int(m[1]) % 24] += 1
    return [count[h] for h in range(24)]


def song_months(records):
    """Months of the recordings: a bird can be seen in a month when it is silent."""
    count = Counter()
    for r in records:
        if r.get("month"):
            count[int(r["month"])] += 1
    return [count[m] for m in range(1, 13)]


def combine(presence, song):
    both = [math.sqrt(a * b) for a, b in zip(presence, song)]
    top = max(both) or 1
    return [round(x / top, 3) for x in both]


def smooth(values, width):
    n = len(values)
    out = []
    for i in range(n):
        w = [math.exp(-(min(abs(i - j), n - abs(i - j)) ** 2) / (2 * width ** 2)) for j in range(n)]
        out.append(sum(a * b for a, b in zip(values, w)) / sum(w))
    return out


def rate(seen, effort, width, prior):
    """Share of the effort that met the species, scaled so its best moment is 1."""
    s, e = smooth(seen, width), smooth(effort, width)
    floor = prior * sum(e) / len(e)
    r = [a / (b + floor) if b + floor else 0 for a, b in zip(s, e)]
    top = max(r) or 1
    return [round(x / top, 3) for x in r]


def candidates(records):
    for r in records:
        if r.get("identificationVerificationStatus") == "uncertain":
            continue
        for m in r.get("extensions", {}).get("http://rs.tdwg.org/ac/terms/Multimedia", []):
            v = {k.rsplit("/", 1)[-1]: x for k, x in m.items()}
            url = v.get("accessURI", "")
            if v.get("type") != "Sound":
                continue
            lic = next((x.get("license") or "" for x in r["media"] if x.get("identifier") == url), "")
            sec = re.match(r"(\d+)", v.get("description", ""))
            rating = int(float(v.get("Rating") or 0))
            if not OK_LICENCES.search(lic) or not sec or rating < 4:
                continue
            sec = int(sec[1])
            if "atypical" in (r.get("behavior") or ""):
                continue
            if not 12 <= sec <= 150:
                continue
            bps = re.search(r"bitrate: (\d+)", v.get("resourceCreationTechnique", ""))
            xc = re.search(r"XC(\d+)", url)
            if not xc:
                continue
            size = sec * int(bps[1]) / 8 if bps else sec * 40000
            yield {"xc": int(xc[1]), "url": url, "page": f"https://xeno-canto.org/{xc[1]}",
                   "recordist": v.get("creator"), "licence": lic, "seconds": sec, "rating": rating,
                   "bytes": round(size), "date": r.get("eventDate"), "time": r.get("eventTime"),
                   "kind": r.get("behavior") or ""}


def best(records):
    def score(c):
        return (c["rating"], "song" in c["kind"], c["bytes"] < 3e6, -abs(c["seconds"] - 45))
    return max(candidates(records), key=score, default=None)


def species(place, name, effort_m, effort_h, effort_s):
    here = get(datasetKey=XC, scientificName=name, mediaType="Sound", limit=300, **box(place))["results"]
    wide = get(datasetKey=XC, scientificName=name, mediaType="Sound", limit=300, country=around(place))["results"]
    if len([r for r in wide if r.get("eventTime")]) < 8:
        wide = get(datasetKey=XC, scientificName=name, mediaType="Sound", limit=300)["results"]
    near = best(here)
    m = months(scientificName=name, **box(place))
    h = hours(wide)
    return {"name": name, "sound": near or best(wide), "local": near is not None,
            "seen": sum(m), "timed": sum(h),
            "month": combine(rate(m, effort_m, 0.6, 0.05), rate(song_months(wide), effort_s, 0.8, 1.0)), "hour": rate(h, effort_h, 1.2, 0.25)}


def run(place):
    effort_m = months(taxonKey=AVES, **box(place))
    with ThreadPoolExecutor(3) as ex:
        pages = ex.map(lambda o: get(datasetKey=XC, limit=300, offset=o, country=around(place))["results"],
                       range(0, 1500, 300))
        sample = [r for p in pages for r in p]
        effort_h, effort_s = hours(sample), song_months(sample)
        found = list(ex.map(lambda s: species(place, s, effort_m, effort_h, effort_s), place["species"]))
    return {**place, "effort": effort_m, "species": found}


if __name__ == "__main__":
    places = json.loads((ROOT / "data/places.json").read_text())
    known = ROOT / "data/selection.json"
    old = {p["id"]: p for p in json.loads(known.read_text())} if known.exists() else {}
    kept = {p["id"] for p in places if p["id"] in old and p["id"] not in sys.argv[1:]
            and [s["name"] for s in old[p["id"]]["species"]] == p["species"]}
    with ThreadPoolExecutor(2) as ex:
        out = list(ex.map(lambda p: old[p["id"]] if p["id"] in kept else run(p), places))
    (ROOT / "data/selection.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    total = 0
    for p in out:
        print("==", p["id"])
        for s in p["species"]:
            c = s["sound"]
            total += c["bytes"] if c else 0
            print(f"{s['name']:28}", "local" if s["local"] else "country", s["seen"], s["timed"],
                  (f"XC{c['xc']} {c['seconds']}s {c['bytes']/1e6:.1f}MB {c['licence'][28:45]} {c['kind']} {c['time']}" if c else "NONE"),
                  "month", max(range(12), key=lambda i: s["month"][i]) + 1, "hour", max(range(24), key=lambda i: s["hour"][i]))
    print(f"total {total/1e6:.0f} MB")
