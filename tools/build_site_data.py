"""Turn data/selection.json into what the page loads: places.json and globe.json.

Usage: build_site_data.py [land-110m.geojson]   (the outline is only needed to redraw the globe)
"""
import json, math, pathlib, sys

sys.dont_write_bytecode = True
from select_sounds import smooth

R = pathlib.Path(__file__).resolve().parent.parent


def inside(lon, lat, ring):
    hit = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
        if (y1 > lat) != (y2 > lat) and lon < (x2 - x1) * (lat - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def unwrap(ring):
    """Keep longitudes continuous where an outline crosses the 180th meridian."""
    out = [ring[0]]
    for lon, lat in ring[1:]:
        out.append((lon + 360 * round((out[-1][0] - lon) / 360), lat))
    return out


def on_land(lon, lat, poly):
    return any(inside(x, lat, poly[0]) and not any(inside(x, lat, h) for h in poly[1:]) for x in (lon - 360, lon, lon + 360))


def globe(path, n=11000):
    shapes = json.loads(pathlib.Path(path).read_text())
    polys = []
    for f in shapes["features"]:
        g = f["geometry"]
        polys += g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    polys = [[unwrap(r) for r in p] for p in polys]
    dots = []
    for i in range(n):  # evenly spread points on a sphere
        lat = math.degrees(math.asin(1 - 2 * (i + .5) / n))
        lon = (i * 137.50776405) % 360 - 180
        if any(on_land(lon, lat, p) for p in polys):
            dots += [round(lon, 1), round(lat, 1)]
    return dots


def hour_curve(s):
    """Fewer than five timed recordings say roughly when, not exactly: widen their peak."""
    if s["timed"] >= 5:
        return s["hour"]
    wide = smooth(s["hour"], 2)
    return [round(x / max(wide), 3) for x in wide]


names = json.loads((R / "data/names.json").read_text())
extra, choice = (json.loads(f.read_text()) if f.exists() else {} for f in (R / "data/extra.json", R / "data/extra_choice.json"))
heard = {}  # one recording per species, whatever the place it comes from
for s in (s for l in extra.values() for s in l):
    for c in s["candidates"]:
        if choice.get(s["name"], c["ref"]) == c["ref"]:
            heard.setdefault(s["name"], c)
out = []
for p in json.loads((R / "data/selection.json").read_text()):
    species = []
    for s in p["species"]:
        if not s["sound"] or not s["timed"]:
            continue  # no usable recording, or no hour to place it
        c, (fr, en) = s["sound"], names["species"][s["name"]]
        species.append({"latin": s["name"], "fr": fr, "en": en, "month": s["month"], "hour": hour_curve(s),
                        "seen": s["seen"], "timed": s["timed"], "group": "bird", "audio": f"audio/XC{c['xc']}.mp3", "ref": f"XC{c['xc']}",
                        "by": c["recordist"], "licence": c["licence"], "page": c["page"]})
    for s in extra.get(p["id"], []):
        if s["name"] not in heard or not s["timed"]:
            continue
        c = heard[s["name"]]
        fr, en = names["species"][s["name"]]
        species.append({"latin": s["name"], "fr": fr, "en": en, "month": s["month"], "hour": hour_curve(s),
                        "seen": s["seen"], "timed": s["timed"], "group": s["group"], "audio": f"audio/{c['ref']}.mp3",
                        "ref": c["ref"], "by": c["recordist"], "licence": c["licence"], "page": c["page"]})
    out.append({"id": p["id"], **names["places"][p["id"]], "effort": p["effort"], "species": species})
(R / "site/data").mkdir(exist_ok=True)
(R / "site/data/places.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
if len(sys.argv) > 1:
    d = globe(sys.argv[1])
    (R / "site/data/globe.json").write_text(json.dumps(d, separators=(",", ":")))
    print(len(d) // 2, "land points")
(R / "data/downloads.tsv").write_text("".join(
    f"XC{s['sound']['xc']}\t{s['sound']['url']}\n" for p in json.loads((R / "data/selection.json").read_text()) for s in p["species"] if s["sound"] and s["timed"]))
