import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";

import { AppRoutes } from "../src/routes/AppRoutes";
import { EMPTY_LIST, ENGINEER, mockApi, SIGNED_OUT } from "./mockApi";
import { renderWithProviders } from "./renderWithProviders";

/** Renders the app at /login with nobody signed in. */
async function openLoginPage(routes: Parameters<typeof mockApi>[0] = {}) {
  const fetchSpy = mockApi({ "GET /api/auth/me": SIGNED_OUT, ...routes });
  renderWithProviders(<AppRoutes />, "/login");
  await screen.findByRole("heading", { level: 1, name: "Sign in" });
  return fetchSpy;
}

async function fillIn(email: string, password: string) {
  if (email) await userEvent.type(screen.getByLabelText(/email address/i), email);
  if (password) await userEvent.type(screen.getByLabelText(/^password/i), password);
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

describe("sign in page (US1, US10)", () => {
  it("has labelled inputs and allows pasting the password", async () => {
    await openLoginPage();

    const password = screen.getByLabelText(/^password/i);
    expect(screen.getByLabelText(/email address/i)).toHaveAttribute("type", "email");
    expect(password).toHaveAttribute("autocomplete", "current-password");
    expect(password).not.toHaveAttribute("onpaste");
    expect(screen.getByText(/paste is allowed/i)).toBeInTheDocument();
  });

  it("shows an error summary with links, and marks fields invalid", async () => {
    const fetchSpy = await openLoginPage();

    await fillIn("", "");

    const summary = await screen.findByRole("alert");
    expect(within(summary).getByText("There is a problem")).toBeInTheDocument();
    const links = within(summary).getAllByRole("link");
    expect(links.map((link) => link.getAttribute("href"))).toEqual([
      "#email",
      "#password",
    ]);
    expect(summary).toHaveFocus();
    const email = screen.getByLabelText(/email address/i);
    expect(email).toHaveAttribute("aria-invalid", "true");
    expect(email).toHaveAccessibleDescription("Enter your email address");
    // Nothing was sent to the server.
    expect(fetchSpy.mock.calls.some(([url]) => url === "/api/auth/login")).toBe(false);
  });

  it("explains an email address in the wrong format", async () => {
    await openLoginPage();

    await fillIn("not-an-email", "secret");

    expect(await screen.findAllByText(/in the correct format/i)).toHaveLength(2);
  });

  it("moves focus to the field when a summary link is followed", async () => {
    await openLoginPage();
    await fillIn("", "x");

    await userEvent.click(await screen.findByRole("link", { name: /enter your email/i }));

    expect(screen.getByLabelText(/email address/i)).toHaveFocus();
  });

  it("shows the server's message for wrong details", async () => {
    await openLoginPage({
      "POST /api/auth/login": {
        status: 401,
        body: {
          error: {
            code: "UNAUTHENTICATED",
            message: "Email address or password is incorrect.",
          },
        },
      },
    });

    await fillIn("alice.w@standardchangeregister.com", "wrong");

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Email address or password is incorrect.",
    );
  });

  it("shows the lockout message", async () => {
    await openLoginPage({
      "POST /api/auth/login": {
        status: 429,
        body: {
          error: {
            code: "ACCOUNT_LOCKED",
            message: "This account is locked. Try again in 15 minutes.",
          },
        },
      },
    });

    await fillIn("alice.w@standardchangeregister.com", "wrong");

    expect(await screen.findByRole("alert")).toHaveTextContent(/try again in 15/i);
  });

  it("shows server field errors against the right input", async () => {
    await openLoginPage({
      "POST /api/auth/login": {
        status: 422,
        body: {
          error: {
            code: "VALIDATION_ERROR",
            message: "There is a problem",
            fields: { email: "Email address is not valid" },
          },
        },
      },
    });

    await fillIn("alice.w@standardchangeregister.com", "secret");

    expect(await screen.findByLabelText(/email address/i)).toHaveAccessibleDescription(
      "Email address is not valid",
    );
  });

  it("signs in with a CSRF token and goes to the change request list", async () => {
    let signedIn = false;
    const fetchSpy = await openLoginPage({
      "GET /api/auth/me": () => (signedIn ? { body: ENGINEER } : SIGNED_OUT),
      ...EMPTY_LIST,
      "POST /api/auth/login": () => {
        signedIn = true;
        return { body: ENGINEER };
      },
    });

    await fillIn("alice.w@standardchangeregister.com", "Engineer-demo-1");

    expect(
      await screen.findByRole("heading", { level: 1, name: "My change requests" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("You are signed in as Alice W.")).toBeInTheDocument();
    const loginCall = fetchSpy.mock.calls.find(([url]) => url === "/api/auth/login");
    expect(loginCall?.[1]?.headers).toMatchObject({ "X-CSRFToken": "test-token" });
  });
});
