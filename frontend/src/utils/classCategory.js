// Picks a picture slot and illustration for a class from its title.
// Photos live in public/images/classes/<key>.jpg (see public/images/README.md).

const CATEGORIES = [
  { key: "yoga", words: ["yoga"], pose: "yoga", gradient: "from-violet-500 to-fuchsia-500" },
  { key: "pilates", words: ["pilates", "stretch", "barre"], pose: "stretch", gradient: "from-fuchsia-500 to-pink-500" },
  { key: "hiit", words: ["hiit", "bootcamp", "cardio", "run"], pose: "run", gradient: "from-orange-500 to-pink-500" },
  { key: "spin", words: ["spin", "cycle", "cycling"], pose: "run", gradient: "from-sky-500 to-violet-500" },
  { key: "zumba", words: ["zumba", "dance", "aerobic"], pose: "stretch", gradient: "from-pink-500 to-amber-400" },
  { key: "strength", words: ["strength", "conditioning", "weight", "lift", "crossfit"], pose: "lift", gradient: "from-slate-600 to-violet-600" },
  { key: "boxing", words: ["box", "kick", "martial"], pose: "lift", gradient: "from-red-500 to-fuchsia-600" }
];

const DEFAULT = { key: "general", pose: "yoga", gradient: "from-violet-500 to-purple-600" };

export function categoryFor(title = "") {
  const lower = title.toLowerCase();

  return (
    CATEGORIES.find((category) => category.words.some((word) => lower.includes(word))) ||
    DEFAULT
  );
}

export function classImageUrl(title) {
  return `/images/classes/${categoryFor(title).key}.jpg`;
}
