"""Pick one iNaturalist candidate per species from the files in raw/.

A good candidate is long enough, does not clip, and stands out from its
background. Writes data/extra_choice.json. To overrule a choice after looking at
the spectrograms or listening, set "pick" in data/extra_species.json.
"""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

R = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / "raw"


def measure(ref):
    src = next(iter(RAW.glob(ref + ".*")), None)
    if not src:
        return None
    pcm = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", src, "-map", "0:a:0", "-af", "highpass=f=200",
                          "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True).stdout
    a = memoryview(pcm[:len(pcm) // 2 * 2]).cast("h")
    n = 1600
    levels = sorted((sum(x * x for x in a[i:i + n:4]) * 4 / n) ** .5 for i in range(0, len(a) - n, n))
    if not levels:
        return None
    pick = lambda q: max(levels[int(q * (len(levels) - 1))], 1)
    clipped = sum(abs(x) > 32600 for x in a[::4]) * 4 / len(a)
    return {"seconds": round(len(a) / 16000, 1), "contrast": round(20 * __import__("math").log10(pick(.9) / pick(.15)), 1),
            "level": round(20 * __import__("math").log10(pick(.9) / 32768), 1), "clipped": round(clipped, 4)}


def score(m, group):
    if not m or m["seconds"] < 4 or m["clipped"] > 0.005:
        return -100
    # cicadas sing without a break: loud is good, contrast says nothing
    return min(m["seconds"], 30) / 3 + (m["level"] / 3 if group == "insect" else m["contrast"] / 1.5 + m["level"] / 6)


if __name__ == "__main__":
    choice = {}
    picks = {s["name"]: s["pick"] for l in json.loads((R / "data/extra_species.json").read_text()).values() for s in l if "pick" in s}
    known = {}
    for s in (s for l in json.loads((R / "data/extra.json").read_text()).values() for s in l):
        known.setdefault(s["name"], {**s, "candidates": []})["candidates"] += s["candidates"]
    for species in [known.values()]:
        for s in species:
            refs = list(dict.fromkeys(c["ref"] for c in s["candidates"]))
            if not refs:
                continue
            with ThreadPoolExecutor(3) as ex:
                found = dict(zip(refs, ex.map(measure, refs)))
            choice[s["name"]] = picks.get(s["name"]) or max(refs, key=lambda r: score(found[r], s["group"]))
            print(s["name"])
            for r in refs:
                print("  ", "*" if r == choice[s["name"]] else " ", r, found[r])
    (R / "data/extra_choice.json").write_text(json.dumps(choice, indent=1))
