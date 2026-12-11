// Vitest setup: adds DOM matchers such as toBeInTheDocument().
import "@testing-library/jest-dom/vitest";
import { cleanup, configure } from "@testing-library/react";
import { afterEach, vi } from "vitest";

// The first test in a file also pays for loading MUI, which can exceed the
// default 1 s wait for findBy* queries on a busy machine.
configure({ asyncUtilTimeout: 3000 });

afterEach(() => {
  cleanup();
  window.localStorage.clear(); // colour mode choice
  window.sessionStorage.clear();
  vi.restoreAllMocks();
});
