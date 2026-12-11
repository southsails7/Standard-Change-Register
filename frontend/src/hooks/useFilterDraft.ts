import { useState, type ChangeEvent, type FormEvent } from "react";

type TextFilters<F> = { [K in keyof F]: string };

export function hasValues(filters: object): boolean {
  return Object.values(filters).some((value) => value !== "");
}

interface FilterDraftOptions<F> {
  applied: F;
  empty: F;
  range: { from: keyof F; to: keyof F };
  onApply: (filters: F) => void;
}

export function useFilterDraft<F extends TextFilters<F>>({
  applied,
  empty,
  range,
  onApply,
}: FilterDraftOptions<F>) {
  const [draft, setDraft] = useState(applied);
  const [rangeError, setRangeError] = useState(false);

  const field = (key: keyof F) => ({
    value: draft[key],
    onChange: (event: ChangeEvent<HTMLInputElement>) =>
      setDraft({ ...draft, [key]: event.target.value }),
  });

  const apply = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = Object.fromEntries(
      Object.entries<string>(draft).map(([key, value]) => [key, value.trim()]),
    ) as F;
    const from: string = trimmed[range.from];
    const to: string = trimmed[range.to];
    const outOfOrder = from !== "" && to !== "" && to < from;
    setRangeError(outOfOrder);
    if (!outOfOrder) onApply(trimmed);
  };

  const clear = () => {
    setDraft(empty);
    setRangeError(false);
    onApply(empty);
  };

  return {
    field,
    apply,
    clear,
    rangeError,
    canClear: hasValues(applied) || hasValues(draft),
  };
}
