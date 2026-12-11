import { useEffect } from "react";
import type { FieldErrors, FieldValues, Path, UseFormSetError } from "react-hook-form";

import type { FieldProblem } from "./ErrorSummary";

export type ToFormField<T extends FieldValues> = (serverField: string) => Path<T> | null;

export function sameNames<T extends FieldValues>(
  fieldIds: Record<string, string>,
): ToFormField<T> {
  return (serverField) => (serverField in fieldIds ? (serverField as Path<T>) : null);
}

export function fieldProblems(
  errors: FieldErrors,
  fieldIds: Record<string, string>,
): FieldProblem[] {
  return Object.entries(fieldIds).flatMap(([field, fieldId]) => {
    const message = errors[field]?.message;
    return typeof message === "string" && message !== "" ? [{ fieldId, message }] : [];
  });
}

export function showFieldErrors<T extends FieldValues>(
  setError: UseFormSetError<T>,
  serverErrors: Record<string, string>,
  toField: ToFormField<T>,
): void {
  for (const [serverField, message] of Object.entries(serverErrors)) {
    const field = toField(serverField);
    if (field) setError(field, { message });
  }
}

export function useServerErrors<T extends FieldValues>(
  serverErrors: Record<string, string> | undefined,
  setError: UseFormSetError<T>,
  toField: ToFormField<T>,
): void {
  useEffect(() => {
    if (serverErrors) showFieldErrors(setError, serverErrors, toField);
  }, [serverErrors, setError, toField]);
}
