import { zodResolver } from "@hookform/resolvers/zod";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import Chip from "@mui/material/Chip";
import Dialog from "@mui/material/Dialog";
import DialogActions from "@mui/material/DialogActions";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import TextField from "@mui/material/TextField";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm, useWatch } from "react-hook-form";

import { isValidationError } from "../api/client";
import { statusStyle } from "../changeRequests/statuses";
import { DataTable, type Column } from "../components/DataTable";
import { ErrorSummary } from "../components/ErrorSummary";
import { fieldProblems, sameNames, showFieldErrors } from "../components/fieldErrors";
import { PageHeader } from "../components/PageHeader";
import { PageLayout } from "../components/PageLayout";
import { QueryStatus } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { useNotify } from "../hooks/useNotify";
import {
  emptyValues,
  fieldIds,
  inputId,
  schemaFor,
  toBody,
  type FieldSpec,
  type FormValues,
  type TextInput,
} from "./fields";

export interface ManagedItem {
  id: number;
  is_active: boolean;
}

export interface ManagedListConfig<
  T extends ManagedItem,
  Input extends TextInput<Input>,
> {
  title: string;
  intro: string;
  /** e.g. "product"; used in "Add a product" and messages. */
  noun: string;
  queryKey: readonly unknown[];
  /** Other cached lists to refresh after a change (e.g. the dropdowns). */
  alsoRefresh: readonly (readonly unknown[])[];
  fields: FieldSpec<Input>[];
  columns: Column<T>[];
  /** How an item is named in buttons and messages, e.g. "SC-004". */
  nameOf: (item: T) => string;
  list: () => Promise<T[]>;
  create: (body: Input) => Promise<T>;
  update: (id: number, body: Partial<Input> | { is_active: boolean }) => Promise<T>;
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

function ItemForm<T extends ManagedItem, Input extends TextInput<Input>>({
  config,
  editing,
  onClose,
  onSaved,
}: {
  config: ManagedListConfig<T, Input>;
  editing: Exclude<Editing<T>, null>;
  onClose: () => void;
  onSaved: (message: string) => void;
}) {
  const { fields } = config;
  const ids = fieldIds(fields);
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
    mutationFn: (body: Input) =>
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
      if (isValidationError(failure)) {
        showFieldErrors(setError, failure.fields, sameNames<FormValues>(ids));
      } else {
        setRefusal(failure.message);
      }
    },
  });

  const problems = fieldProblems(errors, ids);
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

export function ManagedList<T extends ManagedItem, Input extends TextInput<Input>>({
  config,
}: {
  config: ManagedListConfig<T, Input>;
}) {
  useDocumentTitle(config.title);
  const notify = useNotify();
  const queryClient = useQueryClient();
  const { data, isPending, error } = useQuery({
    queryKey: config.queryKey,
    queryFn: config.list,
  });
  const [editing, setEditing] = useState<Editing<T>>(null);
  const [toggleError, setToggleError] = useState<string | null>(null);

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
      notify(
        `${config.nameOf(item)} was ${item.is_active ? "reactivated" : "deactivated"}.`,
      );
    },
    onError: (failure) => setToggleError(failure.message),
  });

  const manageColumns: Column<T>[] = [
    { header: "Status", render: (item) => <ActiveChip active={item.is_active} /> },
    {
      header: "Actions",
      nowrap: true,
      render: (item) => {
        const name = config.nameOf(item);
        const verb = item.is_active ? "Deactivate" : "Reactivate";
        return (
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
              aria-label={`${verb} ${name}`}
              disabled={toggle.isPending}
              onClick={() => toggle.mutate(item)}
            >
              {verb}
            </Button>
          </Stack>
        );
      },
    },
  ];

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <PageHeader
          title={config.title}
          intro={config.intro}
          action={
            <Button variant="contained" onClick={() => setEditing({ mode: "add" })}>
              Add a {config.noun}
            </Button>
          }
        />
        {toggleError ? (
          <Alert severity="error" role="alert">
            {toggleError}
          </Alert>
        ) : null}
        <QueryStatus isPending={isPending} error={error} />
        {data ? (
          <DataTable
            label={config.title}
            columns={[...config.columns, ...manageColumns]}
            rows={data}
            rowKey={(item) => item.id}
          />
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
            notify(message);
          }}
        />
      ) : null}
    </PageLayout>
  );
}
