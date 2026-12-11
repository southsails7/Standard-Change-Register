import { apiGetItems } from "./client";

export interface Product {
  id: number;
  name: string;
  description: string | null;
}

export interface StandardChange {
  id: number;
  code: string;
  title: string;
  description: string | null;
}

export function listProducts() {
  return apiGetItems<Product>("/api/products");
}

export function listStandardChanges() {
  return apiGetItems<StandardChange>("/api/standard-changes");
}
