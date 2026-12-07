// Route table. Phase 2 onwards adds the real pages and role-based guards.
import { Route, Routes } from "react-router";

import { HomePage } from "../pages/HomePage";
import { NotFoundPage } from "../pages/NotFoundPage";

/** All client-side routes, including the catch-all "Page not found". */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
