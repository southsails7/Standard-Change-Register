// Colour mode (light or dark). Until someone chooses, the app follows the
// operating system's setting (prefers-color-scheme); a choice is remembered
// in localStorage on this device. Nothing about it is sent to the server.
import type { PaletteMode } from "@mui/material/styles";
import { createContext, useContext } from "react";

export type ColorModeChoice = PaletteMode | "system";

export const COLOR_MODE_STORAGE_KEY = "scr-colour-mode";

export interface ColorModeValue {
  /** The mode in use. */
  mode: PaletteMode;
  /** What the user chose ("system" until they choose). */
  choice: ColorModeChoice;
  setChoice: (choice: ColorModeChoice) => void;
  /** Switch to the other mode (and remember it). */
  toggle: () => void;
}

export const ColorModeContext = createContext<ColorModeValue | null>(null);

export function readStoredChoice(): ColorModeChoice {
  try {
    const stored = window.localStorage.getItem(COLOR_MODE_STORAGE_KEY);
    return stored === "light" || stored === "dark" ? stored : "system";
  } catch {
    return "system"; // storage blocked (e.g. some privacy settings)
  }
}

export function storeChoice(choice: ColorModeChoice): void {
  try {
    if (choice === "system") window.localStorage.removeItem(COLOR_MODE_STORAGE_KEY);
    else window.localStorage.setItem(COLOR_MODE_STORAGE_KEY, choice);
  } catch {
    // Not remembered, but the switch still works for this visit.
  }
}

export function useColorMode(): ColorModeValue {
  const value = useContext(ColorModeContext);
  if (!value) throw new Error("useColorMode must be used inside ColorModeProvider");
  return value;
}
