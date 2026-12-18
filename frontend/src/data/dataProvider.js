import { createMockDataset } from "./mockData";
import { fetchTSNEDataset } from "./fetchData";

// TODO: mock data > real data
export async function getTracks() {
  // return createMockDataset(1800);
  return fetchTSNEDataset();
}

export async function getDatasetInfo() {
  return {
    method: "t-SNE",
    model: "MERT-v1-330M",
    coordinateFields: ["dim_1", "dim_2"],
    source: "Dane demonstracyjne",
  };
}
