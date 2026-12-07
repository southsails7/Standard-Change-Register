// Shared admin screen for products and the standard change catalogue (US7):
// a table of every item with Edit and Deactivate/Reactivate, and a dialog
// form to add or edit one. Deactivating is a soft delete (rule 8), so it can
// be undone and needs no confirmation step.
import { zodResolver } from "@hookform/resolvers/zod";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { useLocation, useNavigate } from "react-router";

import { ApiError } from "../api/client";
import { statusStyle } from "../changeRequests/statuses";
import { ErrorSummary, type FieldProblem } from "../components/ErrorSummary";
import type { NoticeState } from "../components/NavigationNotice";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import {
  emptyValues,
  inputId,
  schemaFor,
  toBody,
  type FieldSpec,
  type FormValues,
} from "./fields";

export interface ManagedItem {
  id: number;
  is_active: boolean;
}

export interface Column<T> {
  header: string;
  render: (item: T) => React.ReactNode;
}

export interface ManagedListConfig<T extends ManagedItem> {
  title: string;
  intro: string;
  /** e.g. "product"; used in "Add a product" and messages. */
  noun: string;
  queryKey: readonly unknown[];
  /** Other cached lists to refresh after a change (e.g. the dropdowns). */
  alsoRefresh: readonly (readonly unknown[])[];
  fields: FieldSpec[];
  columns: Column<T>[];
  /** How an item is named in buttons and messages, e.g. "SC-004". */
  nameOf: (item: T) => string;
  list: () => Promise<T[]>;
  create: (body: Record<string, string | null>) => Promise<T>;
  update: (id: number, body: Record<string, unknown>) => Promise<T>;
}

/** "Active" or "Inactive" in words, coloured like the matching statuses. */
function ActiveChip({ active }: { active: boolean }) {
  const style = statusStyle(active ? "auto_approved" : "draft", useTheme().palette.mode);
  return (
    <Chip
      size="small"
      variant="outlined"
      label={active ? "Active" : "Inactive"}
      sx={{ color: style.text, borderColor: style.text, fontWeight: 600 }}
    />
  );
}

type Editing<T> = { mode: "add" } | { mode: "edit"; item: T } | null;

function ItemForm<T extends ManagedItem>({
  config,
  editing,
  onClose,
  onSaved,
}: {
  config: ManagedListConfig<T>;
  editing: Exclude<Editing<T>, null>;
  onClose: () => void;
  onSaved: (message: string) => void;
}) {
  const { fields } = config;
  const initial =
    editing.mode === "edit"
      ? Object.fromEntries(
          fields.map((field) => [
            field.name,
            String((editing.item as Record<string, unknown>)[field.name] ?? ""),
          ]),
        )
      : emptyValues(fields);
  const {
    control,
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schemaFor(fields)),
    defaultValues: initial,
    shouldFocusError: false,
  });
  const values = useWatch({ control });
  const [refusal, setRefusal] = useState<string | null>(null);

  const save = useMutation({
    mutationFn: (body: Record<string, string | null>) =>
      editing.mode === "edit"
        ? config.update(editing.item.id, body)
        : config.create(body),
    onSuccess: (item) =>
      onSaved(
        editing.mode === "edit"
          ? `${config.nameOf(item)} was updated.`
          : `${config.nameOf(item)} was added.`,
      ),
    onError: (failure) => {
      if (failure instanceof ApiError && failure.status === 422) {
        for (const [field, message] of Object.entries(failure.fields)) {
          setError(field, { message });
        }
      } else {
        setRefusal(failure.message);
      }
    },
  });

  const problems: FieldProblem[] = fields
    .filter((field) => errors[field.name]?.message)
    .map((field) => ({ fieldId: inputId(field), message: errors[field.name]!.message! }));
  const heading =
    editing.mode === "edit"
      ? `Edit ${config.nameOf(editing.item)}`
      : `Add a ${config.noun}`;

  return (
    <Dialog
      open
      onClose={onClose}
      fullWidth
      maxWidth="sm"
      aria-labelledby="item-form-title"
    >
      <form
        noValidate
        onSubmit={handleSubmit((form) => {
          setRefusal(null);
          save.mutate(toBody(fields, form));
        })}
      >
        <DialogTitle id="item-form-title">{heading}</DialogTitle>
        <DialogContent>
          <Stack spacing={3} sx={{ pt: 1 }}>
            <ErrorSummary problems={problems} />
            {refusal ? (
              <Alert severity="error" role="alert">
                {refusal}
              </Alert>
            ) : null}
            {fields.map((field) => {
              const length = (values[field.name] ?? "").length;
              return (
                <TextField
                  key={field.name}
                  {...register(field.name)}
                  id={inputId(field)}
                  label={field.label}
                  required={field.required}
                  fullWidth
                  multiline={field.multiline}
                  minRows={field.multiline ? 3 : undefined}
                  error={Boolean(errors[field.name])}
                  helperText={
                    errors[field.name]?.message ??
                    `${field.hint ? `${field.hint} ` : ""}${length} of ${field.max} characters`
                  }
                />
              );
            })}
          </Stack>
        </DialogContent>
        <DialogActions sx={{ px: 3, pb: 2 }}>
          <Button onClick={onClose}>Cancel</Button>
          <Button type="submit" variant="contained" disabled={save.isPending}>
            Save
          </Button>
        </DialogActions>
      </form>
    </Dialog>
  );
}

export function ManagedList<T extends ManagedItem>({
  config,
}: {
  config: ManagedListConfig<T>;
}) {
  useDocumentTitle(config.title);
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();
  const { data, isPending, error } = useQuery({
    queryKey: config.queryKey,
    queryFn: config.list,
  });
  const [editing, setEditing] = useState<Editing<T>>(null);
  const [toggleError, setToggleError] = useState<string | null>(null);

  // Announce a confirmation the same way as other pages (US10).
  const confirm = (notice: string) => {
    const state: NoticeState = { notice };
    navigate(location.pathname, { replace: true, state });
  };
  const refresh = () => {
    for (const key of [config.queryKey, ...config.alsoRefresh]) {
      void queryClient.invalidateQueries({ queryKey: key });
    }
  };

  const toggle = useMutation({
    mutationFn: (item: T) => config.update(item.id, { is_active: !item.is_active }),
    onMutate: () => setToggleError(null),
    onSuccess: (item) => {
      refresh();
      confirm(
        `${config.nameOf(item)} was ${item.is_active ? "reactivated" : "deactivated"}.`,
      );
    },
    onError: (failure) => setToggleError(failure.message),
  });

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <Stack
          direction={{ xs: "column", sm: "row" }}
          spacing={2}
          sx={{ justifyContent: "space-between", alignItems: { sm: "center" } }}
        >
          <div>
            <Typography variant="h4" component="h1" gutterBottom>
              {config.title}
            </Typography>
            <Typography>{config.intro}</Typography>
          </div>
          <Button variant="contained" onClick={() => setEditing({ mode: "add" })}>
            Add a {config.noun}
          </Button>
        </Stack>
        {toggleError ? (
          <Alert severity="error" role="alert">
            {toggleError}
          </Alert>
        ) : null}
        {isPending ? <Loading /> : null}
        {error ? <LoadError error={error} /> : null}
        {data ? (
          <Paper>
            <TableContainer>
              <Table aria-label={config.title}>
                <TableHead>
                  <TableRow>
                    {config.columns.map((column) => (
                      <TableCell key={column.header}>{column.header}</TableCell>
                    ))}
                    <TableCell>Status</TableCell>
                    <TableCell>Actions</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.map((item) => {
                    const name = config.nameOf(item);
                    return (
                      <TableRow key={item.id}>
                        {config.columns.map((column) => (
                          <TableCell key={column.header}>{column.render(item)}</TableCell>
                        ))}
                        <TableCell>
                          <ActiveChip active={item.is_active} />
                        </TableCell>
                        <TableCell sx={{ whiteSpace: "nowrap" }}>
                          <Stack direction="row" spacing={1}>
                            <Button
                              size="small"
                              variant="outlined"
                              aria-label={`Edit ${name}`}
                              onClick={() => setEditing({ mode: "edit", item })}
                            >
                              Edit
                            </Button>
                            <Button
                              size="small"
                              variant="outlined"
                              color={item.is_active ? "error" : "primary"}
                              aria-label={`${item.is_active ? "Deactivate" : "Reactivate"} ${name}`}
                              disabled={toggle.isPending}
                              onClick={() => toggle.mutate(item)}
                            >
                              {item.is_active ? "Deactivate" : "Reactivate"}
                            </Button>
                          </Stack>
                        </TableCell>
                      </TableRow>
                    );
                  })}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        ) : null}
      </Stack>
      {editing ? (
        <ItemForm
          config={config}
          editing={editing}
          onClose={() => setEditing(null)}
          onSaved={(message) => {
            setEditing(null);
            refresh();
            confirm(message);
          }}
        />
      ) : null}
    </PageLayout>
  );
}
