import { screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { draftKey, EMPTY_FORM, isFormValues } from "../src/changeRequests/formValues";
import { AppRoutes } from "../src/routes/AppRoutes";
import { loadDraft, saveDraft } from "../src/utils/drafts";
import { EMPTY_LIST, ENGINEER, mockApi, SIGNED_OUT } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

describe("route guard (US1)", () => {
  it("redirects a signed-out visitor to the sign in page", async () => {
    mockApi({ "GET /api/auth/me": SIGNED_OUT });

    renderWithProviders(<AppRoutes />, "/");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Sign in" }),
    ).toBeInTheDocument();
    expect(document.title).toBe("Sign in - Standard Change Register");
  });

  it("sends a signed-in user to their change requests, with role chip and initials", async () => {
    mockApi({ "GET /api/auth/me": { body: ENGINEER }, ...EMPTY_LIST });

    renderWithProviders(<AppRoutes />, "/");

    expect(
      await screen.findByRole("heading", { level: 1, name: "My change requests" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Engineer")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Signed in as Alice W" })).toHaveTextContent(
      "AW",
    );
  });

  it("signs out, returns to sign in and confirms it", async () => {
    saveDraft(draftKey(ENGINEER.id), null, { ...EMPTY_FORM, title: "Unsaved" });
    let signedIn = true;
    mockApi({
      "GET /api/auth/me": () => (signedIn ? { body: ENGINEER } : SIGNED_OUT),
      ...EMPTY_LIST,
      "POST /api/auth/logout": () => {
        signedIn = false;
        return { body: { message: "You have signed out." } };
      },
    });
    renderWithProviders(<AppRoutes />, "/");

    await userEvent.click(await screen.findByRole("button", { name: "Sign out" }));

    expect(
      await screen.findByRole("heading", { level: 1, name: "Sign in" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("You have signed out.")).toBeInTheDocument();
    expect(loadDraft(draftKey(ENGINEER.id), null, isFormValues)).toBeNull();
  });

  it("shows an error if the service cannot be reached", async () => {
    mockApi({
      "GET /api/auth/me": {
        status: 500,
        body: { error: { code: "INTERNAL_ERROR", message: "Something went wrong" } },
      },
    });

    renderWithProviders(<AppRoutes />, "/");

    expect(await screen.findByRole("alert")).toHaveTextContent(/service is unavailable/i);
  });
});

describe("unknown routes (US10)", () => {
  it("shows the Page not found page with a link home", async () => {
    mockApi({ "GET /api/auth/me": SIGNED_OUT });

    renderWithProviders(<AppRoutes />, "/no/such/page");

    expect(
      screen.getByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /go to the home page/i })).toHaveAttribute(
      "href",
      "/",
    );
    expect(document.title).toBe("Page not found - Standard Change Register");
  });
});
