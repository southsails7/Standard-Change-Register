import { useState } from "react";

import { isValidationError } from "../api/client";
import type { ChangeRequestDetail } from "../api/changeRequests";
import type { NoticeState } from "../components/NavigationNotice";
import { useNotify } from "../hooks/useNotify";
import { clearDraft } from "../utils/drafts";
import { toInput, type ChangeRequestFormValues, type SaveIntent } from "./formValues";
import { useSubmitChangeRequest } from "./hooks";
import { savedMessage, submittedMessage } from "./messages";

type SaveRequest = (body: ReturnType<typeof toInput>) => Promise<ChangeRequestDetail>;

export function useSaveFlow(
  saveRequest: SaveRequest,
  isSaving: boolean,
  draftKey?: string,
) {
  const notify = useNotify();
  const submit = useSubmitChangeRequest();
  const [serverErrors, setServerErrors] = useState<Record<string, string>>({});
  const [errorMessage, setErrorMessage] = useState<string | null>(null);

  const open = (
    change: ChangeRequestDetail,
    notice: string,
    severity?: NoticeState["severity"],
  ) => notify(notice, { to: `/requests/${change.id}`, push: true, severity });

  const save = async (values: ChangeRequestFormValues, intent: SaveIntent) => {
    setServerErrors({});
    setErrorMessage(null);
    let saved: ChangeRequestDetail;
    try {
      saved = await saveRequest(toInput(values));
    } catch (error) {
      if (isValidationError(error)) setServerErrors(error.fields);
      else setErrorMessage((error as Error).message);
      return;
    }
    if (draftKey) clearDraft(draftKey);
    if (intent === "draft") {
      open(saved, savedMessage(saved));
      return;
    }
    let submitted: ChangeRequestDetail;
    try {
      submitted = await submit.mutateAsync(saved.id);
    } catch (error) {
      open(
        saved,
        `${saved.reference} was saved as a draft but could not be submitted: ${(error as Error).message}`,
        "error",
      );
      return;
    }
    open(submitted, submittedMessage(submitted));
  };

  return {
    save,
    saving: isSaving || submit.isPending,
    serverErrors,
    errorMessage,
  };
}
