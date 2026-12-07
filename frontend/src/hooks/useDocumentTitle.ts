// Sets the browser tab title for each page (WCAG 2.4.2 Page Titled).
import { useEffect } from "react";

export const APP_NAME = "Standard Change Register";

/** Sets `document.title` to "<pageTitle> - Standard Change Register". */
export function useDocumentTitle(pageTitle: string): void {
  useEffect(() => {
    document.title = `${pageTitle} - ${APP_NAME}`;
  }, [pageTitle]);
}
