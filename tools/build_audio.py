"""Prepare the recordings for the page: raw/XC*.* -> site/audio/XC*.mp3.

Mono, at most 40 s, rumble and hiss lowered, one common loudness.
Usage: build_audio.py [raw folder] [output folder]
"""
import json, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

R = pathlib.Path(__file__).resolve().parent.parent
RAW = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R / "raw"
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else R / "site/audio"
FILTER = ("silenceremove=start_periods=1:start_threshold=-55dB,atrim=0:40,"
          "{low},afftdn=nr=12:nf=-40,loudnorm=I=-20:TP=-2:LRA=14,"
          "afade=t=in:d=0.6,areverse,afade=t=in:d=2,areverse")


# Below its voice, a recording only holds rumble: wind, water, handling.
# "low" and "high" in data/extra_species.json set the band of one species, in
# hertz, to keep a deep roar or to leave out the insects around a frog. "gain",
# in decibels, lifts a faint recording that the noise reduction would erase.
LOW = {"bird": 110, "frog": 250, "insect": 1500, "mammal": 400}
BAND = {s["name"]: s for l in json.loads((R / "data/extra_species.json").read_text()).values() for s in l}


def band(species):
    own = BAND.get(species["latin"], {})
    times = 1 if species["group"] == "bird" else 2
    parts = [f"highpass=f={own.get('low', LOW[species['group']])}"] * times
    if "high" in own:
        parts += [f"lowpass=f={own['high']}"] * 4
    if "gain" in own:
        parts.append(f"volume={own['gain']}dB")
    return ",".join(parts)


def build(job):
    sid, sieve = job
    src = next(iter(RAW.glob(sid + ".*")), None)
    if not src:
        return f"{sid}: sound missing"
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", src, "-map", "0:a:0", "-map_metadata", "-1",
                        "-af", FILTER.format(low=sieve), "-ac", "1", "-ar", "44100", "-b:a", "80k", OUT / (sid + ".mp3")],
                       capture_output=True, text=True)
    if r.returncode:
        return f"{sid}: {r.stderr.strip()[:200]}"
    heard = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-i", OUT / (sid + ".mp3"), "-af", "ebur128=framelog=quiet",
                            "-f", "null", "-"], capture_output=True, text=True).stderr
    loudness = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", heard)[-1])
    return f"{sid}: too quiet, {loudness} LUFS" if loudness < -30 else None


OUT.mkdir(parents=True, exist_ok=True)
ids = [(s["ref"], band(s)) for p in json.loads((R / "site/data/places.json").read_text()) for s in p["species"]]
with ThreadPoolExecutor(4) as ex:
    errors = [e for e in ex.map(build, ids) if e]
print("\n".join(errors) or f"{len(ids)} sounds ready, {sum(f.stat().st_size for f in OUT.glob('*.mp3'))/1e6:.1f} MB")
sys.exit(bool(errors))
