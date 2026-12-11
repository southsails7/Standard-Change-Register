import { ManagedList, type ManagedListConfig } from "../admin/ManagedList";
import {
  createStandardChange,
  listAllStandardChanges,
  updateStandardChange,
  type AdminStandardChange,
  type StandardChangeInput,
} from "../api/admin";
import {
  SC_DESCRIPTION_MAX,
  SC_DESCRIPTION_MIN,
  SC_TITLE_MAX,
  SC_TITLE_MIN,
} from "../api/limits";
import { catalogueKeys } from "../changeRequests/hooks";

const CONFIG: ManagedListConfig<AdminStandardChange, StandardChangeInput> = {
  title: "Standard change catalogue",
  intro:
    "Pre-approved, low-risk types of change. A request that matches an active entry is approved automatically. Codes are assigned for you.",
  noun: "standard change",
  queryKey: ["admin", "standard-changes"],
  alsoRefresh: [catalogueKeys.standardChanges],
  fields: [
    {
      name: "title",
      label: "Title",
      required: true,
      min: SC_TITLE_MIN,
      max: SC_TITLE_MAX,
    },
    {
      name: "description",
      label: "Description",
      required: true,
      min: SC_DESCRIPTION_MIN,
      max: SC_DESCRIPTION_MAX,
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
  create: createStandardChange,
  update: updateStandardChange,
};

export function AdminCataloguePage() {
  return <ManagedList config={CONFIG} />;
}
