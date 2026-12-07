// Admin management of products and the standard change catalogue (US7).
// There is no delete: `is_active: false` deactivates (soft delete).
import { apiGet, apiPatch, apiPost } from "./client";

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

interface ListResponse<T> {
  items: T[];
}

const PRODUCTS = "/api/admin/products";
const CATALOGUE = "/api/admin/standard-changes";

export async function listAllProducts(): Promise<AdminProduct[]> {
  return (await apiGet<ListResponse<AdminProduct>>(PRODUCTS)).items;
}

export function createProduct(body: ProductInput) {
  return apiPost<AdminProduct>(PRODUCTS, body);
}

export function updateProduct(
  id: number,
  body: Partial<ProductInput> & { is_active?: boolean },
) {
  return apiPatch<AdminProduct>(`${PRODUCTS}/${id}`, body);
}

export async function listAllStandardChanges(): Promise<AdminStandardChange[]> {
  return (await apiGet<ListResponse<AdminStandardChange>>(CATALOGUE)).items;
}

export function createStandardChange(body: StandardChangeInput) {
  return apiPost<AdminStandardChange>(CATALOGUE, body);
}

export function updateStandardChange(
  id: number,
  body: Partial<StandardChangeInput> & { is_active?: boolean },
) {
  return apiPatch<AdminStandardChange>(`${CATALOGUE}/${id}`, body);
}
