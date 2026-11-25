const categories = ["A", "B", "C", "D"];
const categoryNames = {
  A: "Kategoria A",
  B: "Kategoria B",
  C: "Kategoria C",
  D: "Kategoria D",
};
const genres = ["Pop", "Rock", "Elektroniczna", "Jazz", "Klasyczna", "Hip-hop", "Ambient"];
const titles = [
  "Northern Lights", "Blue Room", "After the Rain", "Slow Motion",
  "Open Fields", "Night Drive", "Paper Planes", "Soft Focus",
  "Golden Hour", "Hidden Places", "Small Hours", "New Signals",
  "Static Bloom", "Wide Awake", "Far Away", "Quiet City"
];

function random(seed) {
  let value = seed >>> 0;
  return () => {
    value = (value * 1664525 + 1013904223) >>> 0;
    return value / 4294967296;
  };
}

function gaussian(rand) {
  const u = Math.max(rand(), 1e-9);
  const v = rand();
  return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
}

export function createMockDataset(count = 1800) {
  const rand = random(20261125);
  const centers = [
    [-2.0, 1.2], [1.7, 1.6], [-1.3, -1.8], [2.0, -1.4]
  ];

  return Array.from({ length: count }, (_, index) => {
    const category = categories[index % categories.length];
    const center = centers[categories.indexOf(category)];
    const genre = genres[Math.floor(rand() * genres.length)];
    return {
      id: `track-${index + 1}`,
      Song: `${titles[Math.floor(rand() * titles.length)]} ${String(index + 1).padStart(4, "0")}`,
      Quadrant: category,
      Genres: genre,
      dim_1: center[0] + gaussian(rand) * 0.68,
      dim_2: center[1] + gaussian(rand) * 0.62,
    };
  });
}

export const categoryLabels = categoryNames;
export const categoryColors = {
  A: "#e07a5f",
  B: "#3d8fbd",
  C: "#78a66a",
  D: "#a18ac4",
};
