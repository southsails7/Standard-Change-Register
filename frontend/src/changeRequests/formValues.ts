import { z } from "zod";

import type { StandardChange } from "../api/catalogue";
import type { ChangeRequestDetail, ChangeRequestInput } from "../api/changeRequests";
import {
  CHANGE_DESCRIPTION_MAX,
  CHANGE_DESCRIPTION_MIN,
  CHANGE_TITLE_MAX,
  CHANGE_TITLE_MIN,
} from "../api/limits";
import { todayInLondon } from "../utils/dates";

/** Radio value for "Something else" (no catalogue match: needs review). */
export const SOMETHING_ELSE = "other";

export const formSchema = z.object({
  product_id: z.string().min(1, "Select a product"),
  planned_date: z
    .string()
    .min(1, "Enter planned date")
    .refine((value) => value >= todayInLondon(), {
      message: "Planned date must be today or in the future",
    }),
  title: z
    .string()
    .trim()
    .min(1, "Enter title")
    .min(CHANGE_TITLE_MIN, `Title must be at least ${CHANGE_TITLE_MIN} characters`)
    .max(CHANGE_TITLE_MAX, `Title must be ${CHANGE_TITLE_MAX} characters or fewer`),
  description: z
    .string()
    .trim()
    .min(1, "Enter description")
    .min(
      CHANGE_DESCRIPTION_MIN,
      `Description must be at least ${CHANGE_DESCRIPTION_MIN} characters`,
    )
    .max(
      CHANGE_DESCRIPTION_MAX,
      `Description must be ${CHANGE_DESCRIPTION_MAX} characters or fewer`,
    ),
  standard_change: z.string().min(1, "Choose a type of change"),
});

export type ChangeRequestFormValues = z.infer<typeof formSchema>;
export type FormField = keyof ChangeRequestFormValues;
export type SaveIntent = "draft" | "submit";

/** Fields in page order (for the error summary) with their input ids. */
export const FIELD_IDS: Record<FormField, string> = {
  product_id: "product",
  planned_date: "planned-date",
  title: "title",
  description: "description",
  standard_change: "type-of-change",
};

/** Maps a server field name to the form's (they differ for one field). */
export function formFieldFor(serverField: string): FormField | null {
  const field = serverField === "standard_change_id" ? "standard_change" : serverField;
  return field in FIELD_IDS ? (field as FormField) : null;
}

export const EMPTY_FORM: ChangeRequestFormValues = {
  product_id: "",
  planned_date: "",
  title: "",
  description: "",
  standard_change: "",
};

/** Form values for editing an existing request. A catalogue entry that has
 *  been deactivated is not offered, so the engineer must choose again. */
export function valuesFromDetail(
  change: ChangeRequestDetail,
  standardChanges: StandardChange[],
): ChangeRequestFormValues {
  const current = change.standard_change;
  const stillActive = current && standardChanges.some((item) => item.id === current.id);
  return {
    product_id: String(change.product.id),
    planned_date: change.planned_date,
    title: change.title,
    description: change.description,
    standard_change: current ? (stillActive ? String(current.id) : "") : SOMETHING_ELSE,
  };
}

export function draftKey(userId: number, changeId?: number): string {
  return `change-request:${userId}:${changeId ?? "new"}`;
}

export function sameFormValues(
  a: ChangeRequestFormValues,
  b: ChangeRequestFormValues,
): boolean {
  return (Object.keys(EMPTY_FORM) as FormField[]).every((field) => a[field] === b[field]);
}

export function isFormValues(values: unknown): values is ChangeRequestFormValues {
  return (
    typeof values === "object" &&
    values !== null &&
    Object.keys(EMPTY_FORM).every(
      (field) => typeof (values as Record<string, unknown>)[field] === "string",
    )
  );
}

export function toInput(values: ChangeRequestFormValues): ChangeRequestInput {
  return {
    product_id: Number(values.product_id),
    planned_date: values.planned_date,
    title: values.title.trim(),
    description: values.description.trim(),
    standard_change_id:
      values.standard_change === SOMETHING_ELSE ? null : Number(values.standard_change),
  };
}
