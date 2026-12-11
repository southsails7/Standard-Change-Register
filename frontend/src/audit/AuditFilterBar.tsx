import TextField from "@mui/material/TextField";

import { AUDIT_ACTIONS, NO_AUDIT_FILTERS, type AuditFilters } from "../api/audit";
import { SEARCH_MAX } from "../api/limits";
import { FilterPanel } from "../components/FilterPanel";
import { useFilterDraft } from "../hooks/useFilterDraft";

interface AuditFilterBarProps {
  filters: AuditFilters;
  onApply: (filters: AuditFilters) => void;
}

const RANGE_MESSAGE = "To must be the same as or after from";

export function AuditFilterBar({ filters, onApply }: AuditFilterBarProps) {
  const form = useFilterDraft({
    applied: filters,
    empty: NO_AUDIT_FILTERS,
    range: { from: "from", to: "to" },
    onApply,
  });

  return (
    <FilterPanel
      label="Filter the audit log"
      onApply={form.apply}
      onClear={form.clear}
      canClear={form.canClear}
    >
      <TextField
        id="audit-q"
        label="Search"
        helperText="User, action, reference or details"
        {...form.field("q")}
        slotProps={{ htmlInput: { maxLength: SEARCH_MAX } }}
        sx={{ flex: 2 }}
      />
      <TextField
        id="audit-action"
        label="Action"
        select
        {...form.field("action")}
        slotProps={{ select: { native: true }, inputLabel: { shrink: true } }}
        sx={{ flex: 1, minWidth: 200 }}
      >
        <option value="">Any action</option>
        {AUDIT_ACTIONS.map((action) => (
          <option key={action} value={action}>
            {action}
          </option>
        ))}
      </TextField>
      <TextField
        id="audit-from"
        label="From"
        type="date"
        {...form.field("from")}
        slotProps={{ inputLabel: { shrink: true } }}
      />
      <TextField
        id="audit-to"
        label="To"
        type="date"
        {...form.field("to")}
        error={form.rangeError}
        helperText={form.rangeError ? RANGE_MESSAGE : undefined}
        slotProps={{ inputLabel: { shrink: true } }}
      />
    </FilterPanel>
  );
}
