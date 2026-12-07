// Admin: products (US7). Duplicate names are refused by the server (409).
import {
  createProduct,
  listAllProducts,
  updateProduct,
  type AdminProduct,
  type ProductInput,
} from "../api/admin";
import { ManagedList, type ManagedListConfig } from "../admin/ManagedList";

const CONFIG: ManagedListConfig<AdminProduct> = {
  title: "Products",
  intro:
    "Products that change requests are raised against. Deactivated products cannot receive new requests.",
  noun: "product",
  queryKey: ["admin", "products"],
  alsoRefresh: [["products"]],
  fields: [
    { name: "name", label: "Name", required: true, min: 2, max: 100 },
    {
      name: "description",
      label: "Description",
      required: false,
      max: 500,
      multiline: true,
      hint: "Optional.",
    },
  ],
  columns: [
    { header: "Name", render: (item) => item.name },
    { header: "Description", render: (item) => item.description ?? "" },
  ],
  nameOf: (item) => item.name,
  list: listAllProducts,
  create: (body) => createProduct(body as unknown as ProductInput),
  update: (id, body) => updateProduct(id, body),
};

export function AdminProductsPage() {
  return <ManagedList config={CONFIG} />;
}
