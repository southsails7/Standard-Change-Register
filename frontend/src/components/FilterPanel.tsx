import Button from "@mui/material/Button";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import type { FormEvent, ReactNode } from "react";

interface FilterPanelProps {
  label: string;
  onApply: (event: FormEvent) => void;
  onClear: () => void;
  canClear: boolean;
  children: ReactNode;
}

export function FilterPanel({
  label,
  onApply,
  onClear,
  canClear,
  children,
}: FilterPanelProps) {
  return (
    <Paper
      component="form"
      role="search"
      aria-label={label}
      onSubmit={onApply}
      noValidate
      sx={{ p: 2 }}
    >
      <Stack
        direction={{ xs: "column", md: "row" }}
        spacing={2}
        sx={{ alignItems: { md: "flex-start" } }}
      >
        {children}
      </Stack>
      <Stack direction="row" spacing={2} sx={{ mt: 2 }}>
        <Button type="submit" variant="contained">
          Apply filters
        </Button>
        {canClear ? (
          <Button type="button" variant="outlined" onClick={onClear}>
            Clear filters
          </Button>
        ) : null}
      </Stack>
    </Paper>
  );
}
