// A change request's status as a labelled chip (text, not colour alone),
// coloured for the current light or dark mode.
import Chip from "@mui/material/Chip";
import { useTheme } from "@mui/material/styles";

import type { ChangeStatus } from "../api/changeRequests";
import { statusStyle } from "../changeRequests/statuses";

export function StatusChip({ status }: { status: ChangeStatus }) {
  const style = statusStyle(status, useTheme().palette.mode);
  return (
    <Chip
      label={style.label}
      size="small"
      variant="outlined"
      sx={{
        bgcolor: style.background,
        color: style.text,
        borderColor: style.text,
        fontWeight: 600,
      }}
    />
  );
}
