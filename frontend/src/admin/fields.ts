import { z } from "zod";

export interface FieldSpec {
  name: string;
  label: string;
  required: boolean;
  min?: number;
  max: number;
  multiline?: boolean;
  hint?: string;
}

export type FormValues = Record<string, string>;

function rule(field: FieldSpec) {
  const lower = field.label.toLowerCase();
  let text = z.string().trim();
  if (field.required) text = text.min(1, `Enter ${lower}`);
  if (field.min) {
    const min = field.min;
    text = text.refine((value) => value === "" || value.length >= min, {
      message: `${field.label} must be at least ${min} characters`,
    }) as unknown as z.ZodString;
  }
  return text.max(field.max, `${field.label} must be ${field.max} characters or fewer`);
}

export function schemaFor(fields: FieldSpec[]) {
  return z.object(Object.fromEntries(fields.map((field) => [field.name, rule(field)])));
}

export function emptyValues(fields: FieldSpec[]): FormValues {
  return Object.fromEntries(fields.map((field) => [field.name, ""]));
}

/** Form values as an API body: optional blanks become null. */
export function toBody(
  fields: FieldSpec[],
  values: FormValues,
): Record<string, string | null> {
  return Object.fromEntries(
    fields.map((field) => {
      const value = values[field.name]?.trim() ?? "";
      return [field.name, value === "" && !field.required ? null : value];
    }),
  );
}

/** The id of each field's input, for the error summary links. */
export function inputId(field: FieldSpec): string {
  return `admin-${field.name}`;
}
