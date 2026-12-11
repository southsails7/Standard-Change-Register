import Button from "@mui/material/Button";

import { useColorMode } from "../theme/colorMode";
import { DarkModeIcon, LightModeIcon } from "./icons";

export function ColorModeToggle() {
  const { mode, toggle } = useColorMode();
  const dark = mode === "dark";
  return (
    <Button
      color="inherit"
      onClick={toggle}
      aria-pressed={dark}
      startIcon={dark ? <DarkModeIcon /> : <LightModeIcon />}
      sx={{ minHeight: 44 }}
    >
      Dark mode
    </Button>
  );
}
