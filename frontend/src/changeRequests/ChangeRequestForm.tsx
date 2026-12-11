import { zodResolver } from "@hookform/resolvers/zod";
import Alert from "@mui/material/Alert";
import Button from "@mui/material/Button";
import FormControl from "@mui/material/FormControl";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormHelperText from "@mui/material/FormHelperText";
import FormLabel from "@mui/material/FormLabel";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";
import { Controller, useForm, useWatch } from "react-hook-form";

import type { Product, StandardChange } from "../api/catalogue";
import { CHANGE_DESCRIPTION_MAX, CHANGE_TITLE_MAX } from "../api/limits";
import { ErrorSummary } from "../components/ErrorSummary";
import { fieldProblems, useServerErrors } from "../components/fieldErrors";
import { todayInLondon } from "../utils/dates";
import { clearDraft, loadDraft, saveDraft } from "../utils/drafts";
import {
  FIELD_IDS,
  formFieldFor,
  formSchema,
  isFormValues,
  sameFormValues,
  SOMETHING_ELSE,
  type ChangeRequestFormValues,
  type SaveIntent,
} from "./formValues";

export interface FormDraft {
  key: string;
  version: string | null;
}

interface ChangeRequestFormProps {
  initialValues: ChangeRequestFormValues;
  products: Product[];
  standardChanges: StandardChange[];
  onSave: (values: ChangeRequestFormValues, intent: SaveIntent) => void;
  saving: boolean;
  /** Field errors from a 422 response, keyed by the server's field names. */
  serverErrors?: Record<string, string>;
  draft?: FormDraft;
}

function startingValues(initialValues: ChangeRequestFormValues, draft?: FormDraft) {
  const kept = draft ? loadDraft(draft.key, draft.version, isFormValues) : null;
  const restored = kept && !sameFormValues(kept, initialValues) ? kept : null;
  return {
    initial: initialValues,
    values: restored ?? initialValues,
    restored: !!restored,
  };
}

function RestoredNotice({ onDiscard }: { onDiscard: () => void }) {
  return (
    <Alert severity="info" role="status">
      <Stack spacing={1} sx={{ alignItems: "flex-start" }}>
        <span>Your unsaved changes have been restored.</span>
        <Button variant="outlined" color="inherit" size="small" onClick={onDiscard}>
          Discard unsaved changes
        </Button>
      </Stack>
    </Alert>
  );
}

/** Live message saying what will happen on submit (US3). */
function OutcomeMessage({ choice }: { choice: StandardChange | "other" | null }) {
  if (choice === null) {
    return (
      <Alert severity="info" role="status">
        Choose a type of change to see whether it will be approved automatically.
      </Alert>
    );
  }
  if (choice === SOMETHING_ELSE) {
    return (
      <Alert severity="warning" role="status">
        This change does not match the standard change catalogue, so it will be sent to a
        security reviewer when you submit it.
      </Alert>
    );
  }
  return (
    <Alert severity="success" role="status">
      This change matches {choice.code} {choice.title}, so it will be auto-approved when
      you submit it.
    </Alert>
  );
}

export function ChangeRequestForm({
  initialValues,
  products,
  standardChanges,
  onSave,
  saving,
  serverErrors,
  draft,
}: ChangeRequestFormProps) {
  const [start] = useState(() => startingValues(initialValues, draft));
  const [showRestored, setShowRestored] = useState(start.restored);
  const {
    control,
    register,
    handleSubmit,
    setError,
    reset,
    subscribe,
    formState: { errors },
  } = useForm<ChangeRequestFormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: start.values,
    shouldFocusError: false, // the error summary takes focus instead
  });

  useServerErrors(serverErrors, setError, formFieldFor);

  const storageKey = draft?.key;
  const draftVersion = draft?.version ?? null;
  useEffect(() => {
    if (storageKey === undefined) return;
    return subscribe({
      formState: { values: true },
      callback: ({ values }) => {
        if (sameFormValues(values, start.initial)) clearDraft(storageKey);
        else saveDraft(storageKey, draftVersion, values);
      },
    });
  }, [subscribe, storageKey, draftVersion, start.initial]);

  const discardDraft = () => {
    reset(start.initial);
    if (storageKey !== undefined) clearDraft(storageKey);
    setShowRestored(false);
    document.getElementById(FIELD_IDS.product_id)?.focus();
  };

  const title = useWatch({ control, name: "title" });
  const description = useWatch({ control, name: "description" });
  const choiceValue = useWatch({ control, name: "standard_change" });
  const choice =
    choiceValue === SOMETHING_ELSE
      ? SOMETHING_ELSE
      : (standardChanges.find((item) => String(item.id) === choiceValue) ?? null);

  const problems = fieldProblems(errors, FIELD_IDS);

  const save = (intent: SaveIntent) => handleSubmit((values) => onSave(values, intent));
  const typeError = errors.standard_change?.message;

  return (
    <Stack spacing={3} component="form" noValidate onSubmit={save("submit")}>
      {showRestored ? <RestoredNotice onDiscard={discardDraft} /> : null}
      <ErrorSummary problems={problems} />

      <TextField
        {...register("product_id")}
        id={FIELD_IDS.product_id}
        label="Product"
        select
        required
        fullWidth
        slotProps={{ select: { native: true }, inputLabel: { shrink: true } }}
        error={Boolean(errors.product_id)}
        helperText={errors.product_id?.message}
      >
        <option value="">Choose a product</option>
        {products.map((product) => (
          <option key={product.id} value={product.id}>
            {product.name}
          </option>
        ))}
      </TextField>

      <TextField
        {...register("planned_date")}
        id={FIELD_IDS.planned_date}
        label="Planned date"
        type="date"
        required
        sx={{ maxWidth: 240 }}
        slotProps={{ inputLabel: { shrink: true }, htmlInput: { min: todayInLondon() } }}
        error={Boolean(errors.planned_date)}
        helperText={errors.planned_date?.message ?? "Today or later"}
      />

      <TextField
        {...register("title")}
        id={FIELD_IDS.title}
        label="Title"
        required
        fullWidth
        error={Boolean(errors.title)}
        helperText={
          errors.title?.message ?? `${title.length} of ${CHANGE_TITLE_MAX} characters`
        }
      />

      <TextField
        {...register("description")}
        id={FIELD_IDS.description}
        label="Description"
        required
        fullWidth
        multiline
        minRows={4}
        error={Boolean(errors.description)}
        helperText={
          errors.description?.message ??
          `What will change and why. ${description.length} of ${CHANGE_DESCRIPTION_MAX} characters`
        }
      />

      <FormControl component="fieldset" error={Boolean(typeError)} required>
        <FormLabel component="legend">Type of change</FormLabel>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 1 }}>
          Choose the matching standard change. Matching changes are approved
          automatically.
        </Typography>
        <Controller
          name="standard_change"
          control={control}
          render={({ field }) => (
            <RadioGroup
              {...field}
              aria-describedby={typeError ? "type-of-change-error" : undefined}
            >
              {standardChanges.map((item, index) => (
                <FormControlLabel
                  key={item.id}
                  value={String(item.id)}
                  control={
                    <Radio
                      slotProps={{
                        input: index === 0 ? { id: FIELD_IDS.standard_change } : {},
                      }}
                    />
                  }
                  label={`${item.code} ${item.title}`}
                />
              ))}
              <FormControlLabel
                value={SOMETHING_ELSE}
                control={
                  <Radio
                    slotProps={{
                      input:
                        standardChanges.length === 0
                          ? { id: FIELD_IDS.standard_change }
                          : {},
                    }}
                  />
                }
                label="Something else (needs a security review)"
              />
            </RadioGroup>
          )}
        />
        {typeError ? (
          <FormHelperText id="type-of-change-error">{typeError}</FormHelperText>
        ) : null}
      </FormControl>

      <OutcomeMessage choice={choice} />

      <Stack direction={{ xs: "column", sm: "row" }} spacing={2}>
        <Button type="submit" variant="contained" disabled={saving}>
          Submit
        </Button>
        <Button
          type="button"
          variant="outlined"
          disabled={saving}
          onClick={save("draft")}
        >
          Save draft
        </Button>
      </Stack>
    </Stack>
  );
}
