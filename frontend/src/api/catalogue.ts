// Active products and standard changes, for the "Raise a change" form.
import { apiGet } from "./client";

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

interface ListResponse<T> {
  items: T[];
}

export async function listProducts(): Promise<Product[]> {
  return (await apiGet<ListResponse<Product>>("/api/products")).items;
}

export async function listStandardChanges(): Promise<StandardChange[]> {
  return (await apiGet<ListResponse<StandardChange>>("/api/standard-changes")).items;
}
