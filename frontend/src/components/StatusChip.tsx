// A change request's status as a labelled chip (text, not colour alone).
import Chip from "@mui/material/Chip";

import type { ChangeStatus } from "../api/changeRequests";
import { STATUS_STYLES } from "../changeRequests/statuses";

export function StatusChip({ status }: { status: ChangeStatus }) {
  const style = STATUS_STYLES[status];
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
