import {
  createStandardChange,
  listAllStandardChanges,
  updateStandardChange,
  type AdminStandardChange,
  type StandardChangeInput,
} from "../api/admin";
import { ManagedList, type ManagedListConfig } from "../admin/ManagedList";

const CONFIG: ManagedListConfig<AdminStandardChange> = {
  title: "Standard change catalogue",
  intro:
    "Pre-approved, low-risk types of change. A request that matches an active entry is approved automatically. Codes are assigned for you.",
  noun: "standard change",
  queryKey: ["admin", "standard-changes"],
  alsoRefresh: [["standard-changes"]],
  fields: [
    { name: "title", label: "Title", required: true, min: 5, max: 120 },
    {
      name: "description",
      label: "Description",
      required: true,
      min: 10,
      max: 1000,
      multiline: true,
      hint: "What the change covers and its limits.",
    },
  ],
  columns: [
    { header: "Code", render: (item) => item.code },
    { header: "Title", render: (item) => item.title },
    { header: "Description", render: (item) => item.description ?? "" },
  ],
  nameOf: (item) => item.code,
  list: listAllStandardChanges,
  create: (body) => createStandardChange(body as unknown as StandardChangeInput),
  update: (id, body) => updateStandardChange(id, body),
};

export function AdminCataloguePage() {
  return <ManagedList config={CONFIG} />;
}
