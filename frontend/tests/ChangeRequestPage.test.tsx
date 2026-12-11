import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { ChangeRequestDetail } from "../src/api/changeRequests";
import { draftKey, valuesFromDetail } from "../src/changeRequests/formValues";
import { AppRoutes } from "../src/routes/AppRoutes";
import { saveDraft } from "../src/utils/drafts";
import {
  CATALOGUE_ROUTES,
  daysFromToday,
  makeDetail,
  REVIEWER,
  STANDARD_CHANGES,
} from "./fixtures";
import { ENGINEER, mockApi, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

function openDetail(
  detail: ChangeRequestDetail,
  routes: Record<string, MockHandler> = {},
  user: object = ENGINEER,
  path = "/requests/13",
) {
  const fetchSpy = mockApi({
    "GET /api/auth/me": { body: user },
    "GET /api/change-requests/13": { body: detail },
    ...routes,
  });
  renderWithProviders(<AppRoutes />, path);
  return fetchSpy;
}

describe("change request detail", () => {
  it("shows the request's details", async () => {
    openDetail(makeDetail({ status: "draft" }));

    expect(
      await screen.findByRole("heading", { level: 1, name: "CR-0013: Add reset button" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Draft")).toBeInTheDocument();
    expect(screen.getByText("SC-004 Minor user interface change")).toBeInTheDocument();
    expect(screen.getByText("Not classified yet")).toBeInTheDocument();
    expect(screen.getAllByText("7 Dec 2026, 14:05")).toHaveLength(2); // created, updated
    expect(document.title).toBe("CR-0013 - Standard Change Register");
  });

  it("shows the reviewer's decision and comment", async () => {
    openDetail(
      makeDetail({
        status: "rejected",
        risk_level: "high",
        actions: ["edit"],
        reviews: [
          {
            id: 1,
            decision: "rejected",
            comment: "Scope it to the release bucket only.",
            decided_at: "2026-12-06T10:00:00Z",
            reviewer: { id: 2, name: "Bob W" },
          },
        ],
      }),
    );

    expect(
      await screen.findByText("Rejected by Bob W on 6 Dec 2026, 10:00"),
    ).toBeInTheDocument();
    expect(screen.getByText("Scope it to the release bucket only.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Edit" })).toHaveAttribute(
      "href",
      "/requests/13/edit",
    );
    expect(screen.queryByRole("button", { name: "Submit" })).toBeNull();
  });

  it("offers only the actions the server allows", async () => {
    openDetail(makeDetail({ status: "pending_review", actions: [] }));

    await screen.findByRole("heading", { level: 1 });

    expect(screen.queryByRole("button", { name: "Submit" })).toBeNull();
    expect(screen.queryByRole("link", { name: "Edit" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Mark as implemented" })).toBeNull();
  });

  it("submits a draft and confirms the outcome", async () => {
    const pending = makeDetail({
      status: "pending_review",
      risk_level: "high",
      standard_change: null,
    });
    let submitted = false;
    openDetail(makeDetail({ actions: ["edit", "submit"] }), {
      "GET /api/change-requests/13": () => ({
        body: submitted ? pending : makeDetail({ actions: ["edit", "submit"] }),
      }),
      "POST /api/change-requests/13/submit": () => {
        submitted = true;
        return { body: pending };
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Submit" }));

    expect(
      await screen.findByText("CR-0013 was sent to a security reviewer."),
    ).toBeInTheDocument();
    expect(await screen.findByText("Pending review")).toBeInTheDocument();
  });

  it("marks an approved request as implemented", async () => {
    const implemented = makeDetail({ status: "implemented" });
    openDetail(makeDetail({ status: "approved", actions: ["implement"] }), {
      "POST /api/change-requests/13/implement": { body: implemented },
    });

    await userEvent.click(
      await screen.findByRole("button", { name: "Mark as implemented" }),
    );

    expect(
      await screen.findByText("CR-0013 was marked as implemented."),
    ).toBeInTheDocument();
  });

  it("explains a refused action", async () => {
    openDetail(makeDetail({ actions: ["edit", "submit"] }), {
      "POST /api/change-requests/13/submit": {
        status: 422,
        body: {
          error: {
            code: "VALIDATION_ERROR",
            message: "There is a problem with the information you entered.",
            fields: { planned_date: "Planned date must be today or in the future" },
          },
        },
      },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Submit" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "There is a problem with the information you entered.",
    );
  });

  it("shows the permission message from the server", async () => {
    openDetail(
      makeDetail(),
      {
        "GET /api/change-requests/13": {
          status: 403,
          body: {
            error: {
              code: "FORBIDDEN",
              message: "You can only view your own change requests.",
            },
          },
        },
      },
      ENGINEER,
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "You can only view your own change requests.",
    );
  });

  it("treats a non-numeric id as page not found", async () => {
    openDetail(makeDetail(), {}, REVIEWER, "/requests/abc");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
  });
});

describe("edit a change request (rule 2)", () => {
  it("prefills the form and sends the edited values", async () => {
    const rejected = makeDetail({
      status: "rejected",
      planned_date: daysFromToday(5),
      actions: ["edit"],
    });
    const fetchSpy = openDetail(
      rejected,
      {
        ...CATALOGUE_ROUTES,
        "PATCH /api/change-requests/13": {
          body: makeDetail({ status: "draft", actions: ["edit", "submit"] }),
        },
      },
      ENGINEER,
      "/requests/13/edit",
    );

    const title = await screen.findByLabelText(/^title/i);
    expect(title).toHaveValue("Add reset button");
    expect(screen.getByText(/returns this request to draft/i)).toBeInTheDocument();
    expect(screen.getByLabelText("SC-004 Minor user interface change")).toBeChecked();
    await userEvent.clear(title);
    await userEvent.type(title, "Add a reset button");
    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    expect(await screen.findByText("CR-0013 was saved as a draft.")).toBeInTheDocument();
    const patch = fetchSpy.mock.calls.find(([, init]) => init?.method === "PATCH");
    expect(JSON.parse(String(patch?.[1]?.body))).toMatchObject({
      title: "Add a reset button",
      standard_change_id: 4,
    });
  });

  it.each([
    ["restores an unsaved edit", "2026-12-07T14:05:00Z", "Add a reset button"],
    [
      "drops an unsaved edit if the request has changed since",
      "2026-12-01T09:00:00Z",
      "Add reset button",
    ],
  ])("%s", async (_name, version, expectedTitle) => {
    const draft = makeDetail({ status: "draft", actions: ["edit", "submit"] });
    saveDraft(draftKey(ENGINEER.id, 13), version, {
      ...valuesFromDetail(draft, STANDARD_CHANGES),
      title: "Add a reset button",
    });
    openDetail(draft, CATALOGUE_ROUTES, ENGINEER, "/requests/13/edit");

    expect(await screen.findByLabelText(/^title/i)).toHaveValue(expectedTitle);
  });

  it("explains that an approved request can no longer be edited", async () => {
    openDetail(
      makeDetail({ status: "approved", actions: ["implement"] }),
      CATALOGUE_ROUTES,
      ENGINEER,
      "/requests/13/edit",
    );

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "CR-0013 can no longer be edited.",
    );
    expect(screen.queryByLabelText(/^title/i)).toBeNull();
  });
});
