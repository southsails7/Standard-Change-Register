import TextField from "@mui/material/TextField";

import type { Product } from "../api/catalogue";
import { NO_FILTERS, type ChangeRequestFilters } from "../api/changeRequests";
import { SEARCH_MAX } from "../api/limits";
import { FilterPanel } from "../components/FilterPanel";
import { useFilterDraft } from "../hooks/useFilterDraft";
import { FILTER_STATUSES } from "./filters";
import { STATUS_STYLES } from "./statuses";

interface FilterBarProps {
  filters: ChangeRequestFilters;
  products: Product[];
  onApply: (filters: ChangeRequestFilters) => void;
}

const RANGE_MESSAGE = "Planned to must be the same as or after planned from";

export function FilterBar({ filters, products, onApply }: FilterBarProps) {
  const form = useFilterDraft({
    applied: filters,
    empty: NO_FILTERS,
    range: { from: "planned_from", to: "planned_to" },
    onApply,
  });

  return (
    <FilterPanel
      label="Filter change requests"
      onApply={form.apply}
      onClear={form.clear}
      canClear={form.canClear}
    >
      <TextField
        id="filter-q"
        label="Search"
        helperText="Reference or title"
        {...form.field("q")}
        slotProps={{ htmlInput: { maxLength: SEARCH_MAX } }}
        sx={{ flex: 2 }}
      />
      <TextField
        id="filter-status"
        label="Status"
        select
        {...form.field("status")}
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
        {...form.field("product_id")}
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
        {...form.field("planned_from")}
        slotProps={{ inputLabel: { shrink: true } }}
      />
      <TextField
        id="filter-to"
        label="Planned to"
        type="date"
        {...form.field("planned_to")}
        error={form.rangeError}
        helperText={form.rangeError ? RANGE_MESSAGE : undefined}
        slotProps={{ inputLabel: { shrink: true } }}
      />
    </FilterPanel>
  );
}
