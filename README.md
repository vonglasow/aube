# Aube

Écouter un lieu de la Terre, au mois et à l'heure de son choix.

La page est statique : aucun serveur, aucun compte, aucun pisteur. Le navigateur
mélange de vrais enregistrements selon la présence et les heures de chant de
chaque espèce.

## Construire

Il faut Python 3, ffmpeg et Node (pour les tests).

    python3 tools/select_sounds.py       # choisit les espèces et les sons (GBIF)
    python3 tools/build_site_data.py     # écrit site/data/places.json
    bash tools/download_sounds.sh        # télécharge les sons dans raw/
    python3 tools/build_audio.py         # prépare site/audio/
    node --test test/                    # vérifie le modèle

`tools/build_site_data.py` accepte un contour des terres en GeoJSON pour
redessiner le globe.

## Voir la page

    python3 -m http.server 8080 --directory site

## Sources et droits

- Code : licence [MIT](LICENSE). Elle ne couvre ni les sons de `site/audio/`, ni les
  données de `data/` et `site/data/`, qui gardent les droits de leurs sources.
- Sons : [www.xeno-canto.org](https://xeno-canto.org). Chaque auteur est cité
  dans la page. Les sons modifiés et leur mélange restent sous la licence de
  l'original, CC BY-NC-SA 4.0 le plus souvent : pas d'usage commercial.
- Observations : [GBIF.org](https://www.gbif.org).
- Contour des terres : Natural Earth, domaine public.
