import { apiGetItems, apiPatch, apiPost } from "./client";

export interface AdminProduct {
  id: number;
  name: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AdminStandardChange {
  id: number;
  code: string;
  title: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface ProductInput {
  name: string;
  description: string | null;
}

export interface StandardChangeInput {
  title: string;
  description: string;
}

export type ActiveUpdate<Input> = Partial<Input> & { is_active?: boolean };

const PRODUCTS = "/api/admin/products";
const CATALOGUE = "/api/admin/standard-changes";

export function listAllProducts() {
  return apiGetItems<AdminProduct>(PRODUCTS);
}

export function createProduct(body: ProductInput) {
  return apiPost<AdminProduct>(PRODUCTS, body);
}

export function updateProduct(id: number, body: ActiveUpdate<ProductInput>) {
  return apiPatch<AdminProduct>(`${PRODUCTS}/${id}`, body);
}

export function listAllStandardChanges() {
  return apiGetItems<AdminStandardChange>(CATALOGUE);
}

export function createStandardChange(body: StandardChangeInput) {
  return apiPost<AdminStandardChange>(CATALOGUE, body);
}

export function updateStandardChange(
  id: number,
  body: ActiveUpdate<StandardChangeInput>,
) {
  return apiPatch<AdminStandardChange>(`${CATALOGUE}/${id}`, body);
}
