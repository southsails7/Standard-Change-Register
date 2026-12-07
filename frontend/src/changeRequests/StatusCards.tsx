// Dashboard cards: how many requests are in each status (US4). Each card is
// a link that filters the list to that status.
import Card from "@mui/material/Card";
import CardActionArea from "@mui/material/CardActionArea";
import Grid from "@mui/material/Grid";
import { useTheme } from "@mui/material/styles";
import Typography from "@mui/material/Typography";
import { Link as RouterLink } from "react-router";

import type { DashboardCounts } from "../api/changeRequests";
import { CARD_STATUSES } from "./filters";
import { statusStyle } from "./statuses";

export function StatusCards({ counts }: { counts: DashboardCounts["counts"] }) {
  const { mode } = useTheme().palette;
  return (
    <Grid
      container
      spacing={2}
      component="ul"
      aria-label="Requests by status"
      sx={{ p: 0, m: 0, listStyle: "none" }}
    >
      {CARD_STATUSES.map((status) => {
        const style = statusStyle(status, mode);
        return (
          <Grid key={status} size={{ xs: 6, md: 3 }} component="li">
            <Card variant="outlined" sx={{ borderTop: 4, borderTopColor: style.text }}>
              <CardActionArea
                component={RouterLink}
                to={`/requests?status=${status}`}
                sx={{ p: 2 }}
              >
                <Typography
                  variant="h4"
                  component="p"
                  sx={{ color: style.text, fontWeight: 600 }}
                >
                  {counts[status]}
                </Typography>
                <Typography>{style.label}</Typography>
              </CardActionArea>
            </Card>
          </Grid>
        );
      })}
    </Grid>
  );
}
