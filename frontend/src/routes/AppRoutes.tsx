// Route table: one entry per page, each with its role guard.
import { Navigate, Route, Routes, useLocation, useParams } from "react-router";

import { AccessibilityPage } from "../pages/AccessibilityPage";
import { AdminCataloguePage } from "../pages/AdminCataloguePage";
import { AdminProductsPage } from "../pages/AdminProductsPage";
import { AuditLogPage } from "../pages/AuditLogPage";
import { CataloguePage } from "../pages/CataloguePage";
import { ChangeRequestPage } from "../pages/ChangeRequestPage";
import { EditChangePage } from "../pages/EditChangePage";
import { LoginPage } from "../pages/LoginPage";
import { MyRequestsPage } from "../pages/MyRequestsPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { RaiseChangePage } from "../pages/RaiseChangePage";
import { ReviewQueuePage } from "../pages/ReviewQueuePage";
import { CAN_RAISE } from "../auth/roles";
import { RequireAuth } from "./RequireAuth";

/** Reads `:id` from the URL; anything but a positive whole number is a 404. */
function WithChangeRequestId({ render }: { render: (id: number) => React.ReactElement }) {
  const id = Number(useParams().id);
  return Number.isInteger(id) && id > 0 ? render(id) : <NotFoundPage />;
}

/** "/" goes to the change request list, keeping any notice (e.g. "signed in"). */
function HomeRedirect() {
  const location = useLocation();
  return <Navigate to="/requests" replace state={location.state} />;
}

/** All client-side routes, including the catch-all "Page not found". */
export function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/accessibility" element={<AccessibilityPage />} />
      <Route path="/" element={<HomeRedirect />} />
      <Route
        path="/requests"
        element={
          <RequireAuth>
            <MyRequestsPage />
          </RequireAuth>
        }
      />
      <Route
        path="/requests/new"
        element={
          <RequireAuth roles={CAN_RAISE}>
            <RaiseChangePage />
          </RequireAuth>
        }
      />
      <Route
        path="/requests/:id"
        element={
          <RequireAuth>
            <WithChangeRequestId render={(id) => <ChangeRequestPage id={id} />} />
          </RequireAuth>
        }
      />
      <Route
        path="/requests/:id/edit"
        element={
          <RequireAuth roles={CAN_RAISE}>
            <WithChangeRequestId render={(id) => <EditChangePage id={id} />} />
          </RequireAuth>
        }
      />
      <Route
        path="/review"
        element={
          <RequireAuth roles={["reviewer"]}>
            <ReviewQueuePage />
          </RequireAuth>
        }
      />
      <Route
        path="/catalogue"
        element={
          <RequireAuth roles={["engineer", "reviewer"]}>
            <CataloguePage />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/products"
        element={
          <RequireAuth roles={["admin"]}>
            <AdminProductsPage />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/catalogue"
        element={
          <RequireAuth roles={["admin"]}>
            <AdminCataloguePage />
          </RequireAuth>
        }
      />
      <Route
        path="/admin/audit"
        element={
          <RequireAuth roles={["admin"]}>
            <AuditLogPage />
          </RequireAuth>
        }
      />
      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  );
}
