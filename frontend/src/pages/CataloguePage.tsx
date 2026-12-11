import Stack from "@mui/material/Stack";

import type { StandardChange } from "../api/catalogue";
import { useStandardChanges } from "../changeRequests/hooks";
import { DataTable, type Column } from "../components/DataTable";
import { PageHeader } from "../components/PageHeader";
import { PageLayout } from "../components/PageLayout";
import { QueryStatus } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

const COLUMNS: Column<StandardChange>[] = [
  { header: "Code", render: (entry) => entry.code, nowrap: true },
  { header: "Title", render: (entry) => entry.title },
  { header: "What it covers", render: (entry) => entry.description },
];

export function CataloguePage() {
  useDocumentTitle("Standard change catalogue");
  const { data, isPending, error } = useStandardChanges();

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <PageHeader
          title="Standard change catalogue"
          intro="These low-risk changes are pre-approved. Choose the matching one when you raise a change and it will be approved automatically. Anything else goes to a security reviewer."
        />
        <QueryStatus isPending={isPending} error={error} />
        {data ? (
          <DataTable
            label="Standard change catalogue"
            columns={COLUMNS}
            rows={data}
            rowKey={(entry) => entry.id}
          />
        ) : null}
      </Stack>
    </PageLayout>
  );
}
