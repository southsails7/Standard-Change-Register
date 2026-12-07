// GOV.UK-style error summary: lists every problem at the top of a form, with
// links that move focus to the field (WCAG 3.3.1 Error Identification).
import Alert from "@mui/material/Alert";
import AlertTitle from "@mui/material/AlertTitle";
import Link from "@mui/material/Link";
import { useEffect, useRef } from "react";

/** One problem: the id of the invalid input and the message to show. */
export interface FieldProblem {
  fieldId: string;
  message: string;
}

interface ErrorSummaryProps {
  problems: FieldProblem[];
}

/** Renders nothing when there are no problems. Takes focus when it appears
 *  so screen reader and keyboard users are told what went wrong. */
export function ErrorSummary({ problems }: ErrorSummaryProps) {
  const ref = useRef<HTMLDivElement>(null);
  const hasProblems = problems.length > 0;

  useEffect(() => {
    if (hasProblems) {
      ref.current?.focus();
    }
  }, [hasProblems, problems]);

  if (!hasProblems) {
    return null;
  }
  return (
    <Alert
      severity="error"
      ref={ref}
      tabIndex={-1}
      aria-labelledby="error-summary-title"
      sx={{ "&:focus": { outline: "3px solid", outlineColor: "error.main" } }}
    >
      <AlertTitle id="error-summary-title">There is a problem</AlertTitle>
      <ul style={{ margin: 0, paddingLeft: "1.25rem" }}>
        {problems.map((problem) => (
          <li key={problem.fieldId}>
            <Link
              href={`#${problem.fieldId}`}
              color="inherit"
              // At least 24px tall (WCAG 2.5.8 Target Size), as each link is
              // its own target rather than part of a sentence.
              sx={{ display: "inline-block", minHeight: 24, py: "2px" }}
              onClick={(event) => {
                event.preventDefault();
                document.getElementById(problem.fieldId)?.focus();
              }}
            >
              {problem.message}
            </Link>
          </li>
        ))}
      </ul>
    </Alert>
  );
}
