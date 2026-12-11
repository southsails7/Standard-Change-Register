import { ManagedList, type ManagedListConfig } from "../admin/ManagedList";
import {
  createProduct,
  listAllProducts,
  updateProduct,
  type AdminProduct,
  type ProductInput,
} from "../api/admin";
import {
  PRODUCT_DESCRIPTION_MAX,
  PRODUCT_NAME_MAX,
  PRODUCT_NAME_MIN,
} from "../api/limits";
import { catalogueKeys } from "../changeRequests/hooks";

const CONFIG: ManagedListConfig<AdminProduct, ProductInput> = {
  title: "Products",
  intro:
    "Products that change requests are raised against. Deactivated products cannot receive new requests.",
  noun: "product",
  queryKey: ["admin", "products"],
  alsoRefresh: [catalogueKeys.products],
  fields: [
    {
      name: "name",
      label: "Name",
      required: true,
      min: PRODUCT_NAME_MIN,
      max: PRODUCT_NAME_MAX,
    },
    {
      name: "description",
      label: "Description",
      required: false,
      max: PRODUCT_DESCRIPTION_MAX,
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
  create: createProduct,
  update: updateProduct,
};

export function AdminProductsPage() {
  return <ManagedList config={CONFIG} />;
}
