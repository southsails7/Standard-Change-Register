import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

/** The page's h1, an optional introduction and an optional main action. */
export function PageHeader({
  title,
  intro,
  action,
}: {
  title: string;
  intro?: ReactNode;
  action?: ReactNode;
}) {
  return (
    <Stack
      direction={{ xs: "column", sm: "row" }}
      spacing={2}
      sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
    >
      <div>
        <Typography variant="h4" component="h1" gutterBottom={Boolean(intro)}>
          {title}
        </Typography>
        {intro ? <Typography>{intro}</Typography> : null}
      </div>
      {action}
    </Stack>
  );
}
