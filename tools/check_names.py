"""Print the French and English names GBIF knows for each chosen species."""
import json, pathlib, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parent.parent
def get(u): return json.load(urllib.request.urlopen("https://api.gbif.org/v1/species/" + u, timeout=30))
def names(n):
    k = get("match?" + urllib.parse.urlencode({"name": n, "class": "Aves"}))
    k = k.get("acceptedUsageKey") or k.get("usageKey")
    v = get(f"{k}/vernacularNames?limit=300")["results"]
    pick = lambda l: sorted({x["vernacularName"] for x in v if x.get("language") == l})[:5]
    return n, pick("fra"), pick("eng")
if __name__ == "__main__":
    S = [s for p in json.loads((R / "data/places.json").read_text()) for s in p["species"]]
    with ThreadPoolExecutor(4) as ex:
        for r in ex.map(names, S): print(*r, sep=" | ")
