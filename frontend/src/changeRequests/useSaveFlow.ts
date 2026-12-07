// The save flow shared by "Raise a change" and "Edit": save the request, then
// (for Submit) submit it, then open its page with a confirmation (US10).
import { useState } from "react";
import { useNavigate } from "react-router";

import { ApiError } from "../api/client";
import type { ChangeRequestDetail } from "../api/changeRequests";
import type { NoticeState } from "../components/NavigationNotice";
import { toInput, type ChangeRequestFormValues, type SaveIntent } from "./formValues";
import { useSubmitChangeRequest } from "./hooks";
import { savedMessage, submittedMessage } from "./messages";

type SaveRequest = (body: ReturnType<typeof toInput>) => Promise<ChangeRequestDetail>;

export function useSaveFlow(saveRequest: SaveRequest, isSaving: boolean) {
  const navigate = useNavigate();
  const submit = useSubmitChangeRequest();
  const [serverErrors, setServerErrors] = useState<Record<string, string>>({});
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const open = (change: ChangeRequestDetail, state: NoticeState) =>
    navigate(`/requests/${change.id}`, { state });

  const handleError = (error: Error) => {
    if (error instanceof ApiError && error.status === 422 && error.fields) {
      setServerErrors(error.fields);
      return;
    }
    setErrorMessage(error.message);
  };

  const save = async (values: ChangeRequestFormValues, intent: SaveIntent) => {
    setServerErrors({});
    setErrorMessage(null);
    let saved: ChangeRequestDetail;
    try {
      saved = await saveRequest(toInput(values));
    } catch (error) {
      handleError(error as Error);
      return;
    }
    if (intent === "draft") {
      open(saved, { notice: savedMessage(saved) });
      return;
    }
    let submitted: ChangeRequestDetail;
    try {
      submitted = await submit.mutateAsync(saved.id);
    } catch (error) {
      open(saved, {
        notice: `${saved.reference} was saved as a draft but could not be submitted: ${(error as Error).message}`,
        severity: "error",
      });
      return;
    }
    open(submitted, { notice: submittedMessage(submitted) });
  };

  return {
    save,
    saving: isSaving || submit.isPending,
    serverErrors,
    errorMessage,
  };
}
