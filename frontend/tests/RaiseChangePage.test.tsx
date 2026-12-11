import { fireEvent, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { draftKey, EMPTY_FORM, isFormValues } from "../src/changeRequests/formValues";
import { AppRoutes } from "../src/routes/AppRoutes";
import { loadDraft, saveDraft } from "../src/utils/drafts";
import { ADMIN, CATALOGUE_ROUTES, daysFromToday, makeDetail, REVIEWER } from "./fixtures";
import { ENGINEER, mockApi, SIGNED_OUT, type MockHandler } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

/** Opens /requests/new as an engineer, with extra API routes. */
async function openForm(routes: Record<string, MockHandler> = {}) {
  const fetchSpy = mockApi({
    "GET /api/auth/me": { body: ENGINEER },
    ...CATALOGUE_ROUTES,
    ...routes,
  });
  renderWithProviders(<AppRoutes />, "/requests/new");
  await screen.findByRole("heading", { level: 1, name: "Raise a change" });
  await screen.findByLabelText(/^product/i);
  return fetchSpy;
}

async function fillValidForm(typeOfChange = "SC-004 Minor user interface change") {
  await userEvent.selectOptions(screen.getByLabelText(/^product/i), "Case Portal");
  fireEvent.change(screen.getByLabelText(/^planned date/i), {
    target: { value: daysFromToday(7) },
  });
  await userEvent.type(screen.getByLabelText(/^title/i), "Add reset button");
  await userEvent.type(
    screen.getByLabelText(/^description/i),
    "Adds a reset button to the search form.",
  );
  await userEvent.click(screen.getByLabelText(typeOfChange));
}

function sentBody(fetchSpy: ReturnType<typeof mockApi>, method: string, url: string) {
  const call = fetchSpy.mock.calls.find(
    ([callUrl, init]) => callUrl === url && init?.method === method,
  );
  return call ? JSON.parse(String(call[1]?.body)) : undefined;
}

describe("raise a change (US2, US3)", () => {
  it("lists active products and catalogue entries, plus Something else", async () => {
    await openForm();

    const product = screen.getByLabelText(/^product/i);
    expect(
      within(product)
        .getAllByRole("option")
        .map((o) => o.textContent),
    ).toEqual(["Choose a product", "Case Portal", "Citizen Notifications"]);
    expect(screen.getByLabelText("SC-001 Static content update")).toBeInTheDocument();
    expect(
      screen.getByLabelText("Something else (needs a security review)"),
    ).toBeInTheDocument();
  });

  it("shows an error summary and sends nothing when fields are missing", async () => {
    const fetchSpy = await openForm();

    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    const summary = await screen.findByRole("alert");
    expect(
      within(summary)
        .getAllByRole("link")
        .map((l) => l.textContent),
    ).toEqual([
      "Select a product",
      "Enter planned date",
      "Enter title",
      "Enter description",
      "Choose a type of change",
    ]);
    expect(screen.getByLabelText(/^title/i)).toHaveAttribute("aria-invalid", "true");
    expect(sentBody(fetchSpy, "POST", "/api/change-requests")).toBeUndefined();
  });

  it("checks lengths and that the planned date is not in the past", async () => {
    await openForm();
    await userEvent.type(screen.getByLabelText(/^title/i), "Hi");
    fireEvent.change(screen.getByLabelText(/^planned date/i), {
      target: { value: daysFromToday(-1) },
    });

    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    expect(await screen.findByLabelText(/^title/i)).toHaveAccessibleDescription(
      "Title must be at least 5 characters",
    );
    expect(screen.getByLabelText(/^planned date/i)).toHaveAccessibleDescription(
      "Planned date must be today or in the future",
    );
  });

  it("counts title characters as you type", async () => {
    await openForm();

    await userEvent.type(screen.getByLabelText(/^title/i), "Hello");

    expect(screen.getByText("5 of 120 characters")).toBeInTheDocument();
  });

  it("says live whether the change will be auto-approved or reviewed", async () => {
    await openForm();
    const outcome = () => screen.getAllByRole("status").at(-1)!;
    expect(outcome()).toHaveTextContent(/choose a type of change/i);

    await userEvent.click(screen.getByLabelText("SC-004 Minor user interface change"));
    expect(outcome()).toHaveTextContent(
      "This change matches SC-004 Minor user interface change, so it will be auto-approved",
    );

    await userEvent.click(
      screen.getByLabelText("Something else (needs a security review)"),
    );
    expect(outcome()).toHaveTextContent(/sent to a security reviewer/i);
  });

  it("saves a draft and opens it with a confirmation", async () => {
    const draft = makeDetail({ actions: ["edit", "submit"] });
    const fetchSpy = await openForm({
      "POST /api/change-requests": { status: 201, body: draft },
      "GET /api/change-requests/13": { body: draft },
    });
    await fillValidForm();

    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    expect(await screen.findByText("CR-0013 was saved as a draft.")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "CR-0013: Add reset button" }),
    ).toBeInTheDocument();
    expect(sentBody(fetchSpy, "POST", "/api/change-requests")).toEqual({
      product_id: 1,
      planned_date: daysFromToday(7),
      title: "Add reset button",
      description: "Adds a reset button to the search form.",
      standard_change_id: 4,
    });
  });

  it("submits straight away and reports auto-approval", async () => {
    const approved = makeDetail({ status: "auto_approved", risk_level: "low" });
    await openForm({
      "POST /api/change-requests": { status: 201, body: makeDetail() },
      "POST /api/change-requests/13/submit": { body: approved },
      "GET /api/change-requests/13": { body: approved },
    });
    await fillValidForm();

    await userEvent.click(screen.getByRole("button", { name: "Submit" }));

    expect(
      await screen.findByText("CR-0013 matched SC-004 and was auto-approved."),
    ).toBeInTheDocument();
  });

  it("sends Something else as no standard change, and reports review", async () => {
    const pending = makeDetail({
      status: "pending_review",
      risk_level: "high",
      standard_change: null,
    });
    const fetchSpy = await openForm({
      "POST /api/change-requests": { status: 201, body: makeDetail() },
      "POST /api/change-requests/13/submit": { body: pending },
      "GET /api/change-requests/13": { body: pending },
    });
    await fillValidForm("Something else (needs a security review)");

    await userEvent.click(screen.getByRole("button", { name: "Submit" }));

    expect(
      await screen.findByText("CR-0013 was sent to a security reviewer."),
    ).toBeInTheDocument();
    expect(
      sentBody(fetchSpy, "POST", "/api/change-requests").standard_change_id,
    ).toBeNull();
  });

  it("shows the server's field errors against the right inputs", async () => {
    await openForm({
      "POST /api/change-requests": {
        status: 422,
        body: {
          error: {
            code: "VALIDATION_ERROR",
            message: "There is a problem with the information you entered.",
            fields: {
              standard_change_id:
                "Select a type of change from the list, or choose Something else",
            },
          },
        },
      },
    });
    await fillValidForm();

    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    expect(
      await screen.findByRole("link", { name: /select a type of change from the list/i }),
    ).toHaveAttribute("href", "#type-of-change");
  });

  it("is open to reviewers as well as engineers", async () => {
    mockApi({ "GET /api/auth/me": { body: REVIEWER }, ...CATALOGUE_ROUTES });

    renderWithProviders(<AppRoutes />, "/requests/new");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Raise a change" }),
    ).toBeInTheDocument();
  });

  it("is not for admins", async () => {
    mockApi({ "GET /api/auth/me": { body: ADMIN } });

    renderWithProviders(<AppRoutes />, "/requests/new");

    expect(
      await screen.findByRole("heading", {
        name: "You do not have permission to view this page",
      }),
    ).toBeInTheDocument();
  });
});

describe("unsaved work (D51)", () => {
  const RESTORED = "Your unsaved changes have been restored.";

  it("is kept when the session ends and restored after signing in again", async () => {
    await openForm({
      "POST /api/change-requests": SIGNED_OUT,
      "POST /api/auth/login": { body: ENGINEER },
    });
    await fillValidForm();
    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    await screen.findByRole("heading", { level: 1, name: "Sign in" });
    await userEvent.type(screen.getByLabelText(/^email address/i), ENGINEER.email);
    await userEvent.type(screen.getByLabelText(/^password/i), "correct-password");
    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    await screen.findByRole("heading", { level: 1, name: "Raise a change" });
    expect(await screen.findByLabelText(/^title/i)).toHaveValue("Add reset button");
    expect(screen.getByLabelText("SC-004 Minor user interface change")).toBeChecked();
    expect(screen.getByText(RESTORED)).toBeInTheDocument();
  });

  it("can be discarded", async () => {
    saveDraft(draftKey(ENGINEER.id), null, { ...EMPTY_FORM, title: "Half a title" });
    await openForm();

    expect(screen.getByLabelText(/^title/i)).toHaveValue("Half a title");
    await userEvent.click(
      screen.getByRole("button", { name: "Discard unsaved changes" }),
    );

    expect(screen.getByLabelText(/^title/i)).toHaveValue("");
    expect(screen.queryByText(RESTORED)).toBeNull();
    expect(screen.getByLabelText(/^product/i)).toHaveFocus();
    expect(loadDraft(draftKey(ENGINEER.id), null, isFormValues)).toBeNull();
  });

  it("is deleted once the request is saved", async () => {
    const draft = makeDetail({ actions: ["edit", "submit"] });
    await openForm({
      "POST /api/change-requests": { status: 201, body: draft },
      "GET /api/change-requests/13": { body: draft },
    });
    await fillValidForm();
    expect(loadDraft(draftKey(ENGINEER.id), null, isFormValues)).not.toBeNull();

    await userEvent.click(screen.getByRole("button", { name: "Save draft" }));

    expect(await screen.findByText("CR-0013 was saved as a draft.")).toBeInTheDocument();
    expect(loadDraft(draftKey(ENGINEER.id), null, isFormValues)).toBeNull();
  });

  it("is never shown to another user", async () => {
    saveDraft(draftKey(99), null, { ...EMPTY_FORM, title: "Someone else's" });
    await openForm();

    expect(screen.getByLabelText(/^title/i)).toHaveValue("");
    expect(screen.queryByText(RESTORED)).toBeNull();
  });
});
