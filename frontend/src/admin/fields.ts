import { z } from "zod";

export type TextInput<Input> = { [K in keyof Input]: string | null };

export interface FieldSpec<Input> {
  name: keyof Input & string;
  label: string;
  required: boolean;
  min?: number;
  max: number;
  multiline?: boolean;
  hint?: string;
}

export type FormValues = Record<string, string>;

function rule<Input>(field: FieldSpec<Input>) {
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

export function schemaFor<Input>(fields: FieldSpec<Input>[]) {
  return z.object(Object.fromEntries(fields.map((field) => [field.name, rule(field)])));
}

export function emptyValues<Input>(fields: FieldSpec<Input>[]): FormValues {
  return Object.fromEntries(fields.map((field) => [field.name, ""]));
}

/** Form values as an API body: optional blanks become null. */
export function toBody<Input>(fields: FieldSpec<Input>[], values: FormValues): Input {
  return Object.fromEntries(
    fields.map((field) => {
      const value = values[field.name]?.trim() ?? "";
      return [field.name, value === "" && !field.required ? null : value];
    }),
  ) as Input;
}

/** The id of each field's input, for the error summary links. */
export function inputId<Input>(field: FieldSpec<Input>): string {
  return `admin-${field.name}`;
}

export function fieldIds<Input>(fields: FieldSpec<Input>[]): Record<string, string> {
  return Object.fromEntries(fields.map((field) => [field.name, inputId(field)]));
}
