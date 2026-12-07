import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import type { QueueItem } from "../src/api/reviews";
import { AppRoutes } from "../src/routes/AppRoutes";
import { makeChange, makeDetail, pageOf, REVIEWER } from "./fixtures";
import { ENGINEER, mockApi, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

const QUEUE = "GET /api/reviews/queue?page=1&page_size=20";
const DECIDE = "POST /api/change-requests/9/reviews";

function queueItem(overrides: Partial<QueueItem> = {}): QueueItem {
  return {
    ...makeChange({
      id: 9,
      reference: "CR-0009",
      title: "New deployment on EKS cluster",
      status: "pending_review",
      risk_level: "high",
      standard_change: null,
    }),
    days_waiting: 4,
    can_review: true,
    ...overrides,
  };
}

const PENDING = makeDetail({
  id: 9,
  reference: "CR-0009",
  title: "New deployment on EKS cluster",
  status: "pending_review",
  risk_level: "high",
  standard_change: null,
  actions: ["review"],
});

function openQueue(routes: Record<string, MockHandler> = {}, path = "/review") {
  const fetchSpy = mockApi({
    "GET /api/auth/me": { body: REVIEWER },
    [QUEUE]: { body: pageOf([queueItem()]) },
    "GET /api/change-requests/9": { body: PENDING },
    ...routes,
  });
  renderWithProviders(<AppRoutes />, path);
  return fetchSpy;
}

function sentDecision(fetchSpy: ReturnType<typeof mockApi>) {
  const call = fetchSpy.mock.calls.find(
    ([url, init]) => url === "/api/change-requests/9/reviews" && init?.method === "POST",
  );
  return call ? JSON.parse(String(call[1]?.body)) : undefined;
}

describe("review queue (US5)", () => {
  it("lists pending requests with how long each has waited", async () => {
    openQueue({
      [QUEUE]: {
        body: pageOf([
          queueItem(),
          queueItem({
            id: 13,
            reference: "CR-0013",
            title: "Add IP allow list",
            requester: { id: 2, name: "Bob W" },
            days_waiting: 1,
            can_review: false,
          }),
        ]),
      },
    });

    const table = await screen.findByRole("table", { name: /waiting for review/i });
    const rows = within(table).getAllByRole("row");
    expect(within(rows[1]!).getByRole("link", { name: "CR-0009" })).toHaveAttribute(
      "href",
      "/review?page=1&id=9",
    );
    expect(within(rows[1]!).getByText("4 days")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("Raised by you")).toBeInTheDocument();
    expect(within(rows[2]!).getByText("1 day")).toBeInTheDocument();
    expect(document.title).toBe("Review queue - Standard Change Register");
  });

  it("says when the queue is empty", async () => {
    openQueue({ [QUEUE]: { body: pageOf([]) } });

    expect(
      await screen.findByText("There are no changes waiting for review."),
    ).toBeInTheDocument();
  });

  it("is only for reviewers", async () => {
    mockApi({ "GET /api/auth/me": { body: ENGINEER } });

    renderWithProviders(<AppRoutes />, "/review");

    expect(
      await screen.findByRole("heading", {
        name: "You do not have permission to view this page",
      }),
    ).toBeInTheDocument();
  });

  it("shows reviewers a Review queue link in the navigation", async () => {
    openQueue();

    const nav = await screen.findByRole("navigation", { name: "Main" });
    expect(within(nav).getByRole("link", { name: "Review queue" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });
});

describe("review decisions (US6)", () => {
  it("opens the selected request with the decision form", async () => {
    openQueue({}, "/review?id=9");

    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "CR-0009: New deployment on EKS cluster",
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Approve" })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Reject" })).toBeInTheDocument();
  });

  it("approves without a comment and confirms it", async () => {
    const approved = makeDetail({ ...PENDING, status: "approved", actions: [] });
    const fetchSpy = openQueue(
      { [DECIDE]: { status: 201, body: approved } },
      "/review?id=9",
    );

    await userEvent.click(await screen.findByRole("radio", { name: "Approve" }));
    await userEvent.click(screen.getByRole("button", { name: "Record decision" }));

    expect(await screen.findByText("CR-0009 was approved.")).toBeInTheDocument();
    expect(sentDecision(fetchSpy)).toEqual({ decision: "approved", comment: null });
  });

  it("requires a comment to reject, and sends nothing without one", async () => {
    const fetchSpy = openQueue({}, "/review?id=9");

    await userEvent.click(await screen.findByRole("radio", { name: "Reject" }));
    await userEvent.click(screen.getByRole("button", { name: "Record decision" }));

    const summary = await screen.findByRole("alert");
    expect(
      within(summary).getByRole("link", {
        name: "Enter a comment explaining why you are rejecting it",
      }),
    ).toHaveAttribute("href", "#comment");
    expect(screen.getByLabelText(/^comment/i)).toHaveAttribute("aria-invalid", "true");
    expect(sentDecision(fetchSpy)).toBeUndefined();
  });

  it("asks for a decision before recording one", async () => {
    openQueue({}, "/review?id=9");

    await userEvent.click(await screen.findByRole("button", { name: "Record decision" }));

    expect(
      await screen.findByRole("link", { name: "Choose approve or reject" }),
    ).toBeInTheDocument();
  });

  it("rejects with a comment and says the engineer can resubmit", async () => {
    const rejected = makeDetail({ ...PENDING, status: "rejected", actions: [] });
    const fetchSpy = openQueue(
      { [DECIDE]: { status: 201, body: rejected } },
      "/review?id=9",
    );

    await userEvent.click(await screen.findByRole("radio", { name: "Reject" }));
    await userEvent.type(
      screen.getByLabelText(/^comment/i),
      "Use the internal load balancer.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Record decision" }));

    expect(
      await screen.findByText(
        "CR-0009 was rejected. Alice W can now edit and resubmit it.",
      ),
    ).toBeInTheDocument();
    expect(sentDecision(fetchSpy)).toEqual({
      decision: "rejected",
      comment: "Use the internal load balancer.",
    });
  });

  it("explains that you cannot review your own request", async () => {
    openQueue(
      { "GET /api/change-requests/9": { body: makeDetail({ ...PENDING, actions: [] }) } },
      "/review?id=9",
    );

    expect(
      await screen.findByText(
        "You raised this request, so another reviewer must decide it.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("radio", { name: "Approve" })).toBeNull();
  });

  it("shows the server's message when someone else decided first", async () => {
    openQueue(
      {
        [DECIDE]: {
          status: 409,
          body: {
            error: {
              code: "CONFLICT",
              message: "CR-0009 cannot be reviewed because it is approved.",
            },
          },
        },
      },
      "/review?id=9",
    );

    await userEvent.click(await screen.findByRole("radio", { name: "Approve" }));
    await userEvent.click(screen.getByRole("button", { name: "Record decision" }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "CR-0009 cannot be reviewed because it is approved.",
    );
  });

  it("shows the server's field errors against the comment", async () => {
    openQueue(
      {
        [DECIDE]: {
          status: 422,
          body: {
            error: {
              code: "VALIDATION_ERROR",
              message: "There is a problem with the information you entered.",
              fields: { comment: "Comment must be at least 10 characters" },
            },
          },
        },
      },
      "/review?id=9",
    );

    await userEvent.click(await screen.findByRole("radio", { name: "Approve" }));
    await userEvent.click(screen.getByRole("button", { name: "Record decision" }));

    expect(
      await screen.findByRole("link", { name: "Comment must be at least 10 characters" }),
    ).toBeInTheDocument();
  });
});

describe("change request page (US6)", () => {
  it("offers another reviewer a link to review the request", async () => {
    mockApi({
      "GET /api/auth/me": { body: REVIEWER },
      "GET /api/change-requests/9": { body: PENDING },
    });

    renderWithProviders(<AppRoutes />, "/requests/9");

    expect(
      await screen.findByRole("link", { name: "Review this change" }),
    ).toHaveAttribute("href", "/review?id=9");
  });
});
