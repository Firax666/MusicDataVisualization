import {endpoints} from "../api";

const categories = ["C0", "C1", "C2", "C3", "C4", "C5","C6", "C7"];
const categoryNames = {
  C0: "Kategoria C0",
  C1: "Kategoria C1",
  C2: "Kategoria C2",
  C3: "Kategoria C3",
  C4: "Kategoria C4",
  C5: "Kategoria C5",
  C6: "Kategoria C6",
  C7: "Kategoria C7",
};

export async function fetchTSNEDataset() {
  const res = await fetch(endpoints.allTSNE);
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  const json = await res.json();
  const rows = Array.isArray(json) ? json : json.results; // handles DRF pagination

  return rows.map((row, index) => ({
    id: `track-${index + 1}`,   
    Song: row.title,
    Quadrant: row.auto_class,
    Genres: row.main_genre,
    dim_1: Number(row.dim_1),   
    dim_2: Number(row.dim_2),
  }));
}

export const categoryLabels = categoryNames;
export const categoryColors = {
  C0: "#2ba6a0", // teal
  C1: "#e07a5f", // terracotta
  C2: "#3d8fbd", // blue
  C3: "#78a66a", // green
  C4: "#a18ac4", // purple
  C5: "#e9b44c", // amber
  C6: "#d96c9d", // pink
  C7: "#8c7b6b", // warm gray-brown
};
