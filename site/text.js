export const TEXT = {
  fr: {
    areas: { france: "France", europe: "Europe", africa: "Afrique", asia: "Asie", oceania: "Océanie", namerica: "Amérique du Nord", samerica: "Amérique du Sud" },
    title: "Aube : écouter un lieu de la Terre", tagline: "Écouter un lieu de la Terre, au mois et à l’heure de son choix.",
    month: "Mois", hour: "Heure locale", play: "Écouter", stop: "Arrêter", dawn: "Aller au lever du jour", night: "Aller à la tombée de la nuit", groups: { frog: "grenouille", insect: "insecte", mammal: "mammifère" }, other: "English",
    globe: "Globe terrestre. Les lieux sont aussi dans la liste de boutons.",
    mute: "Couper", unmute: "Remettre", missing: "Son indisponible",
    heard: (n, t) => n ? `${n} espèce${n > 1 ? "s" : ""} sur ${t} ${n > 1 ? "se font" : "se fait"} probablement entendre à ce moment.` : "Aucune de ces espèces ne se fait probablement entendre à ce moment.",
    howTitle: "Comment c’est fait, et ce qu’il faut savoir",
    how: `<p>Ce paysage sonore est une composition, pas un enregistrement unique. Chaque voix est un vrai enregistrement. L’application les fait chanter ensemble selon le mois et l’heure.</p>
<p>Le mois vient des observations publiées sur GBIF autour du lieu et de la saison des enregistrements. L’heure vient de l’heure des enregistrements faits dans le même pays, ou dans le monde quand le pays en a trop peu.</p>
<p>Les observateurs ne sont pas partout, ni à toute heure. Peu de données ne veut pas dire peu d’animaux. Nous corrigeons ce biais en partie. La nuit et l’hiver restent les moments les moins sûrs.</p>
<p>Chaque lieu réunit jusqu’à sept espèces d’oiseaux, souvent vues et bien enregistrées. S’y ajoutent les grenouilles, les insectes et les mammifères que les contributeurs d’iNaturalist ont enregistrés sur place. Là où ils en ont enregistré peu, comme en Islande, la nuit paraît plus vide qu’elle ne l’est. Il existe bien plus d’espèces. La place de chaque voix autour de vous est inventée.</p>`,
    creditsTitle: "Auteurs des enregistrements",
    credits: `Les sons d’oiseaux viennent de <a href="https://xeno-canto.org">www.xeno-canto.org</a>, les autres (numéros IN) d’<a href="https://www.inaturalist.org">iNaturalist</a>. Ils ont été raccourcis, nettoyés et mis au même volume. Les versions modifiées et leur mélange restent sous la licence indiquée, sans usage commercial. Observations : <a href="https://www.gbif.org">GBIF.org</a>, consulté les 28 et 30 décembre 2026. Contour des terres : Natural Earth.`,
  },
  en: {
    areas: { france: "France", europe: "Europe", africa: "Africa", asia: "Asia", oceania: "Oceania", namerica: "North America", samerica: "South America" },
    title: "Aube: listen to a place on Earth", tagline: "Listen to a place on Earth, in the month and at the hour you choose.",
    month: "Month", hour: "Local time", play: "Listen", stop: "Stop", dawn: "Go to sunrise", night: "Go to nightfall", groups: { frog: "frog", insect: "insect", mammal: "mammal" }, other: "Français",
    globe: "Globe of the Earth. The places are also in the list of buttons.",
    mute: "Mute", unmute: "Unmute", missing: "Sound unavailable",
    heard: (n, t) => n ? `${n} of ${t} species ${n > 1 ? "are" : "is"} likely to be heard now.` : "None of these species is likely to be heard now.",
    howTitle: "How it is made, and what to know",
    how: `<p>This soundscape is a composition, not a single recording. Each voice is a real recording. The application makes them sing together according to the month and the hour.</p>
<p>The month comes from observations published on GBIF around the place, and from the season of the recordings. The hour comes from the time of recordings made in the same country, or in the world when the country has too few.</p>
<p>Observers are not everywhere, nor at every hour. Few data does not mean few animals. We correct part of this bias. Night and winter remain the least certain.</p>
<p>Each place brings together up to seven bird species, often seen and well recorded. Frogs, insects and mammals recorded there by iNaturalist contributors are added. Where they recorded few, as in Iceland, the night seems emptier than it is. Many more species live there. The position of each voice around you is invented.</p>`,
    creditsTitle: "Authors of the recordings",
    credits: `The bird sounds come from <a href="https://xeno-canto.org">www.xeno-canto.org</a>, the others (IN numbers) from <a href="https://www.inaturalist.org">iNaturalist</a>. They were shortened, cleaned and set to one loudness. The modified versions and their mix stay under the licence shown, with no commercial use. Observations: <a href="https://www.gbif.org">GBIF.org</a>, accessed 28 and 30 December 2026. Land outline: Natural Earth.`,
  },
};
