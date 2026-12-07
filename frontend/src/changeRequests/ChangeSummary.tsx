// The labelled facts about a change request, shown on its page and in the
// reviewer's decision panel.
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

import type { ChangeRequest } from "../api/changeRequests";
import { StatusChip } from "../components/StatusChip";
import { formatDate, formatDateTime } from "../utils/dates";
import { riskLabel } from "./statuses";

/** A labelled value in the summary list. */
function SummaryRow({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <Stack direction={{ xs: "column", sm: "row" }} spacing={{ xs: 0, sm: 2 }}>
      <Typography component="dt" sx={{ fontWeight: 600, minWidth: 180 }}>
        {label}
      </Typography>
      <Typography component="dd" sx={{ m: 0 }}>
        {children}
      </Typography>
    </Stack>
  );
}

/** "SC-004 Minor user interface change", or "Something else". */
function typeOfChange(change: ChangeRequest): string {
  return change.standard_change
    ? `${change.standard_change.code} ${change.standard_change.title}`
    : "Something else";
}

export function ChangeSummary({ change }: { change: ChangeRequest }) {
  return (
    <Stack component="dl" spacing={1.5} sx={{ m: 0 }}>
      <SummaryRow label="Status">
        <StatusChip status={change.status} />
      </SummaryRow>
      <SummaryRow label="Product">{change.product.name}</SummaryRow>
      <SummaryRow label="Planned date">{formatDate(change.planned_date)}</SummaryRow>
      <SummaryRow label="Type of change">{typeOfChange(change)}</SummaryRow>
      <SummaryRow label="Risk">{riskLabel(change.risk_level)}</SummaryRow>
      <SummaryRow label="Raised by">{change.requester.name}</SummaryRow>
      <SummaryRow label="Created">{formatDateTime(change.created_at)}</SummaryRow>
      <SummaryRow label="Last updated">{formatDateTime(change.updated_at)}</SummaryRow>
    </Stack>
  );
}
