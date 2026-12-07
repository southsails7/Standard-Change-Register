// Read-only standard change catalogue for engineers and reviewers
// (section 17, row 1): what counts as a pre-approved change.
import Paper from "@mui/material/Paper";
import Stack from "@mui/material/Stack";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TableRow from "@mui/material/TableRow";
import Typography from "@mui/material/Typography";

import { useStandardChanges } from "../changeRequests/hooks";
import { PageLayout } from "../components/PageLayout";
import { LoadError, Loading } from "../components/QueryState";
import { useDocumentTitle } from "../hooks/useDocumentTitle";

export function CataloguePage() {
  useDocumentTitle("Standard change catalogue");
  const { data, isPending, error } = useStandardChanges();

  return (
    <PageLayout maxWidth="lg">
      <Stack spacing={3}>
        <div>
          <Typography variant="h4" component="h1" gutterBottom>
            Standard change catalogue
          </Typography>
          <Typography>
            These low-risk changes are pre-approved. Choose the matching one when you
            raise a change and it will be approved automatically. Anything else goes to a
            security reviewer.
          </Typography>
        </div>
        {isPending ? <Loading /> : null}
        {error ? <LoadError error={error} /> : null}
        {data ? (
          <Paper>
            <TableContainer>
              <Table aria-label="Standard change catalogue">
                <TableHead>
                  <TableRow>
                    <TableCell>Code</TableCell>
                    <TableCell>Title</TableCell>
                    <TableCell>What it covers</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.map((entry) => (
                    <TableRow key={entry.id}>
                      <TableCell sx={{ whiteSpace: "nowrap" }}>{entry.code}</TableCell>
                      <TableCell>{entry.title}</TableCell>
                      <TableCell>{entry.description}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        ) : null}
      </Stack>
    </PageLayout>
  );
}
