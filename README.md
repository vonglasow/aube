# Aube

Listen to a place on Earth, in the month and at the hour you choose.

**Try it: <https://vonglasow.github.io/aube/>**

"Aube" is French for "dawn". The page is static: no server, no account, no
tracker. The browser mixes real recordings according to when each species is
present and when it is heard. The interface is in English and in French.

## Build

You need Python 3, ffmpeg and Node (for the tests).

    python3 tools/find_species.py found/ corsica alps   # list the recorded species of new places
    python3 tools/pick_species.py found/  # pick a varied set, name it (Wikidata)
    python3 tools/select_sounds.py       # choose the recordings (GBIF)
    python3 tools/select_extra.py        # find the other animals (iNaturalist)
    bash tools/download_sounds.sh        # download the recordings into raw/
    python3 tools/choose_extra.py        # keep the best iNaturalist candidates
    python3 tools/build_site_data.py     # write site/data/places.json
    python3 tools/build_audio.py         # prepare site/audio/
    node --test test/                    # check the model

The first two lines are for new places: add the place to `data/places.json` with
an empty species list, and its name, position and clock to `data/names.json`.
Places already searched keep their sounds.

Give `tools/build_site_data.py` a GeoJSON land outline to redraw the globe.

## See the page

    python3 -m http.server 8080 --directory site

## Sources and rights

- Code: [MIT](LICENSE) licence. It covers neither the sounds in `site/audio/`
  nor the data in `data/` and `site/data/`, which keep the terms of their
  sources.
- Sounds: [www.xeno-canto.org](https://xeno-canto.org) for the birds,
  [iNaturalist](https://www.inaturalist.org) for the others. The page credits
  each author. The modified sounds and their mix stay under the licence of the
  original, mostly CC BY-NC-SA 4.0: no commercial use.
- Observations: [GBIF.org](https://www.gbif.org).
- Land outline: Natural Earth, public domain.
