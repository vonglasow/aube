"""Turn data/selection.json into what the page loads: places.json and globe.json.

Usage: build_site_data.py [land-110m.geojson]   (the outline is only needed to redraw the globe)
"""
import json, math, pathlib, sys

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


names = json.loads((R / "data/names.json").read_text())
out = []
for p in json.loads((R / "data/selection.json").read_text()):
    species = []
    for s in p["species"]:
        c, (fr, en) = s["sound"], names["species"][s["name"]]
        species.append({"latin": s["name"], "fr": fr, "en": en, "month": s["month"], "hour": s["hour"],
                        "seen": s["seen"], "timed": s["timed"], "audio": f"audio/XC{c['xc']}.mp3", "xc": c["xc"],
                        "by": c["recordist"], "licence": c["licence"], "page": c["page"], "local": s["local"]})
    out.append({"id": p["id"], **names["places"][p["id"]], "effort": p["effort"], "species": species})
(R / "site/data").mkdir(exist_ok=True)
(R / "site/data/places.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")))
if len(sys.argv) > 1:
    d = globe(sys.argv[1])
    (R / "site/data/globe.json").write_text(json.dumps(d, separators=(",", ":")))
    print(len(d) // 2, "points de terre")
(R / "data/downloads.tsv").write_text("".join(
    f"XC{s['sound']['xc']}\t{s['sound']['url']}\n" for p in json.loads((R / "data/selection.json").read_text()) for s in p["species"]))
