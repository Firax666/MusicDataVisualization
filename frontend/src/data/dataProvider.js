import { createMockDataset } from "./mockData";

// TODO: mock data > real data
export async function getTracks() {
  return createMockDataset(1800);
}

export async function getDatasetInfo() {
  return {
    method: "t-SNE",
    model: "MERT-v1-330M",
    coordinateFields: ["dim_1", "dim_2"],
    source: "Dane demonstracyjne",
  };
}
