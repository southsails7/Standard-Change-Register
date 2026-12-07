// Search and filters for the change request list (US8): free text on
// reference and title, plus status, product and planned-date range, combined
// with AND. The filters live in the URL; this form edits a copy of them.
import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { useState } from "react";

import type { Product } from "../api/catalogue";
import { NO_FILTERS, type ChangeRequestFilters } from "../api/changeRequests";
import { FILTER_STATUSES, hasFilters } from "./filters";
import { STATUS_STYLES } from "./statuses";

interface FilterBarProps {
  filters: ChangeRequestFilters;
  products: Product[];
  onApply: (filters: ChangeRequestFilters) => void;
}

const RANGE_MESSAGE = "Planned to must be the same as or after planned from";

export function FilterBar({ filters, products, onApply }: FilterBarProps) {
  const [draft, setDraft] = useState(filters);
  const [rangeError, setRangeError] = useState(false);

  const set =
    (key: keyof ChangeRequestFilters) => (event: React.ChangeEvent<HTMLInputElement>) =>
      setDraft({ ...draft, [key]: event.target.value });

  const apply = (event: React.FormEvent) => {
    event.preventDefault();
    const outOfOrder =
      draft.planned_from !== "" &&
      draft.planned_to !== "" &&
      draft.planned_to < draft.planned_from;
    setRangeError(outOfOrder);
    if (!outOfOrder) onApply(draft);
  };
  const clear = () => {
    setDraft(NO_FILTERS);
    setRangeError(false);
    onApply(NO_FILTERS);
  };

  return (
    <Paper
      component="form"
      role="search"
      aria-label="Filter change requests"
      onSubmit={apply}
      noValidate
      sx={{ p: 2 }}
    >
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={2}
        sx={{ alignItems: { md: "flex-start" } }}
      >
        <TextField
          id="filter-q"
          label="Search"
          helperText="Reference or title"
          value={draft.q}
          onChange={set("q")}
          slotProps={{ htmlInput: { maxLength: 100 } }}
          sx={{ flex: 2 }}
        />
        <TextField
          id="filter-status"
          label="Status"
          select
          value={draft.status}
          onChange={set("status")}
          slotProps={{ select: { native: true }, inputLabel: { shrink: true } }}
          sx={{ flex: 1, minWidth: 160 }}
        >
          <option value="">Any status</option>
          {FILTER_STATUSES.map((status) => (
            <option key={status} value={status}>
              {STATUS_STYLES[status].label}
            </option>
          ))}
        </TextField>
        <TextField
          id="filter-product"
          label="Product"
          select
          value={draft.product_id}
          onChange={set("product_id")}
          slotProps={{ select: { native: true }, inputLabel: { shrink: true } }}
          sx={{ flex: 1, minWidth: 160 }}
        >
          <option value="">Any product</option>
          {products.map((product) => (
            <option key={product.id} value={product.id}>
              {product.name}
            </option>
          ))}
        </TextField>
        <TextField
          id="filter-from"
          label="Planned from"
          type="date"
          value={draft.planned_from}
          onChange={set("planned_from")}
          slotProps={{ inputLabel: { shrink: true } }}
        />
        <TextField
          id="filter-to"
          label="Planned to"
          type="date"
          value={draft.planned_to}
          onChange={set("planned_to")}
          error={rangeError}
          helperText={rangeError ? RANGE_MESSAGE : undefined}
          slotProps={{ inputLabel: { shrink: true } }}
        />
      </Stack>
      <Stack direction="row" spacing={2} sx={{ mt: 2 }}>
        <Button type="submit" variant="contained">
          Apply filters
        </Button>
        {hasFilters(filters) || hasFilters(draft) ? (
          <Button type="button" variant="outlined" onClick={clear}>
            Clear filters
          </Button>
        ) : null}
      </Stack>
    </Paper>
  );
}
