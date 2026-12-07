// Sign in page (wireframe 1). Client-side checks mirror the server for fast
// feedback, but the server's answer is authoritative.
import { zodResolver } from "@hookform/resolvers/zod";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Link from "@mui/material/Link";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Navigate, Link as RouterLink, useLocation } from "react-router";
import { z } from "zod";

import { ApiError } from "../api/client";
import { useCurrentUser, useLogin } from "../auth/useAuth";
import { ErrorSummary, type FieldProblem } from "../components/ErrorSummary";
import type { NoticeState } from "../components/NavigationNotice";
import { PageLayout } from "../components/PageLayout";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const EMAIL_FORMAT_MESSAGE =
  "Enter an email address in the correct format, like name@standardchangeregister.com";

/** Mirrors the server's LoginRequest schema. */
const loginSchema = z.object({
  email: z
    .string()
    .trim()
    .min(1, "Enter your email address")
    .regex(/^[^@\s]+@[^@\s]+\.[^@\s]+$/, EMAIL_FORMAT_MESSAGE),
  password: z.string().min(1, "Enter your password"),
});

type LoginForm = z.infer<typeof loginSchema>;

const FIELD_IDS: Record<keyof LoginForm, string> = {
  email: "email",
  password: "password",
};

/** Where to go after signing in: the page the user first asked for, or home. */
function useReturnPath(): string {
  const location = useLocation();
  const from = (location.state as { from?: { pathname?: string } } | null)?.from;
  return from?.pathname && from.pathname !== "/login" ? from.pathname : "/";
}

/** The sign in form. */
export function LoginPage() {
  useDocumentTitle("Sign in");
  const returnPath = useReturnPath();
  const { data: currentUser } = useCurrentUser();
  const login = useLogin();
  const [serverMessage, setServerMessage] = useState<string | null>(null);
  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<LoginForm>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: "", password: "" },
    shouldFocusError: false, // the error summary takes focus instead
  });

  // Once signed in (just now, or already) leave the page. A fresh sign-in
  // carries a confirmation for the next page to announce (US10).
  if (currentUser) {
    const state: NoticeState | undefined = login.isSuccess
      ? { notice: `You are signed in as ${currentUser.name}.` }
      : undefined;
    return <Navigate to={returnPath} replace state={state} />;
  }

  const problems: FieldProblem[] = (Object.keys(FIELD_IDS) as (keyof LoginForm)[])
    .filter((field) => errors[field]?.message)
    .map((field) => ({ fieldId: FIELD_IDS[field], message: errors[field]!.message! }));

  const onSubmit = handleSubmit((values) => {
    setServerMessage(null);
    login.mutate(values, {
      onError: (error) => {
        if (error instanceof ApiError && error.status === 422) {
          for (const [field, message] of Object.entries(error.fields)) {
            if (field in FIELD_IDS) {
              setError(field as keyof LoginForm, { message });
            }
          }
          return;
        }
        setServerMessage(error.message);
      },
    });
  });

  return (
    <PageLayout maxWidth="sm">
      <Paper sx={{ p: { xs: 3, sm: 5 }, mt: { xs: 0, sm: 6 } }}>
        <Stack spacing={3} component="form" noValidate onSubmit={onSubmit}>
          <div>
            <Typography variant="h4" component="h1" gutterBottom>
              Sign in
            </Typography>
            <Typography color="text.secondary">
              Use your departmental email address.
            </Typography>
          </div>

          <ErrorSummary problems={problems} />
          {serverMessage ? (
            <Alert severity="error" role="alert">
              {serverMessage}
            </Alert>
          ) : null}

          <TextField
            {...register("email")}
            id={FIELD_IDS.email}
            label="Email address"
            type="email"
            autoComplete="username"
            required
            fullWidth
            error={Boolean(errors.email)}
            helperText={errors.email?.message}
          />
          <TextField
            {...register("password")}
            id={FIELD_IDS.password}
            label="Password"
            type="password"
            autoComplete="current-password"
            required
            fullWidth
            error={Boolean(errors.password)}
            helperText={
              errors.password?.message ??
              "Paste is allowed (WCAG 2.2 accessible authentication)."
            }
          />

          <Button
            type="submit"
            variant="contained"
            size="large"
            fullWidth
            disabled={login.isPending}
          >
            {login.isPending ? "Signing in…" : "Sign in"}
          </Button>

          <Typography variant="body2" color="text.secondary">
            Sessions end after 30 minutes of inactivity.{" "}
            <Link component={RouterLink} to="/accessibility">
              Accessibility statement
            </Link>
          </Typography>
        </Stack>
      </Paper>
    </PageLayout>
  );
}
