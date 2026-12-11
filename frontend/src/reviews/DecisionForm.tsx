import { zodResolver } from "@hookform/resolvers/zod";
import Button from "@mui/material/Button";
import FormControl from "@mui/material/FormControl";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormHelperText from "@mui/material/FormHelperText";
import FormLabel from "@mui/material/FormLabel";
import Radio from "@mui/material/Radio";
import RadioGroup from "@mui/material/RadioGroup";
import Stack from "@mui/material/Stack";
import TextField from "@mui/material/TextField";
import { Controller, useForm, useWatch } from "react-hook-form";

import { COMMENT_MAX } from "../api/limits";
import { ErrorSummary } from "../components/ErrorSummary";
import { fieldProblems, sameNames, useServerErrors } from "../components/fieldErrors";
import {
  DECISION_FIELD_IDS,
  decisionSchema,
  EMPTY_DECISION,
  type DecisionFormValues,
} from "./decision";

const decisionField = sameNames<DecisionFormValues>(DECISION_FIELD_IDS);

interface DecisionFormProps {
  onDecide: (values: DecisionFormValues) => void;
  saving: boolean;
  /** Field errors from a 422 response, keyed by field name. */
  serverErrors?: Record<string, string>;
}

export function DecisionForm({ onDecide, saving, serverErrors }: DecisionFormProps) {
  const {
    control,
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<DecisionFormValues>({
    resolver: zodResolver(decisionSchema),
    defaultValues: EMPTY_DECISION,
    shouldFocusError: false, // the error summary takes focus instead
  });

  useServerErrors(serverErrors, setError, decisionField);

  const decision = useWatch({ control, name: "decision" });
  const comment = useWatch({ control, name: "comment" });

  const problems = fieldProblems(errors, DECISION_FIELD_IDS);
  const decisionError = errors.decision?.message;
  const commentHint =
    decision === "rejected" ? "Required: tell the engineer what to change." : "Optional.";

  return (
    <Stack spacing={3} component="form" noValidate onSubmit={handleSubmit(onDecide)}>
      <ErrorSummary problems={problems} />

      <FormControl component="fieldset" error={Boolean(decisionError)} required>
        <FormLabel component="legend">Decision</FormLabel>
        <Controller
          name="decision"
          control={control}
          render={({ field }) => (
            <RadioGroup
              {...field}
              aria-describedby={decisionError ? "decision-error" : undefined}
            >
              <FormControlLabel
                value="approved"
                control={
                  <Radio slotProps={{ input: { id: DECISION_FIELD_IDS.decision } }} />
                }
                label="Approve"
              />
              <FormControlLabel value="rejected" control={<Radio />} label="Reject" />
            </RadioGroup>
          )}
        />
        {decisionError ? (
          <FormHelperText id="decision-error">{decisionError}</FormHelperText>
        ) : null}
      </FormControl>

      <TextField
        {...register("comment")}
        id={DECISION_FIELD_IDS.comment}
        label="Comment"
        required={decision === "rejected"}
        fullWidth
        multiline
        minRows={4}
        error={Boolean(errors.comment)}
        helperText={
          errors.comment?.message ??
          `${commentHint} ${comment.length} of ${COMMENT_MAX} characters`
        }
      />

      <Stack direction={{ xs: "column", sm: "row" }}>
        <Button type="submit" variant="contained" disabled={saving}>
          Record decision
        </Button>
      </Stack>
    </Stack>
  );
}
