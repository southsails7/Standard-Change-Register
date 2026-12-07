import Paper from "@mui/material/Paper";
import type { SxProps, Theme } from "@mui/material/styles";
import Table from "@mui/material/Table";
import TableBody from "@mui/material/TableBody";
import TableCell from "@mui/material/TableCell";
import TableContainer from "@mui/material/TableContainer";
import TableHead from "@mui/material/TableHead";
import TablePagination from "@mui/material/TablePagination";
import TableRow from "@mui/material/TableRow";
import type { ReactNode } from "react";

export interface Column<T> {
  header: string;
  render: (row: T) => ReactNode;
  nowrap?: boolean;
  sx?: SxProps<Theme>;
}

export interface Paging {
  total: number;
  /** 1-based, as the API returns it. */
  page: number;
  pageSize: number;
  pageSizes: number[];
  onPageChange: (page: number) => void;
  onPageSizeChange?: (pageSize: number) => void;
}

interface DataTableProps<T> {
  label: string;
  columns: Column<T>[];
  rows: T[];
  rowKey: (row: T) => string | number;
  isSelected?: (row: T) => boolean;
  hover?: boolean;
  paging?: Paging;
  sx?: SxProps<Theme>;
}

/** A labelled table that scrolls sideways on narrow screens (WCAG 1.4.10). */
export function DataTable<T>({
  label,
  columns,
  rows,
  rowKey,
  isSelected,
  hover = false,
  paging,
  sx,
}: DataTableProps<T>) {
  return (
    <Paper sx={sx}>
      <TableContainer>
        <Table aria-label={label}>
          <TableHead>
            <TableRow>
              {columns.map((column) => (
                <TableCell key={column.header}>{column.header}</TableCell>
              ))}
            </TableRow>
          </TableHead>
          <TableBody>
            {rows.map((row) => (
              <TableRow key={rowKey(row)} hover={hover} selected={isSelected?.(row)}>
                {columns.map((column) => (
                  <TableCell
                    key={column.header}
                    sx={[
                      column.nowrap ? { whiteSpace: "nowrap" } : {},
                      ...(Array.isArray(column.sx) ? column.sx : [column.sx ?? {}]),
                    ]}
                  >
                    {column.render(row)}
                  </TableCell>
                ))}
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </TableContainer>
      {paging ? (
        <TablePagination
          component="div"
          count={paging.total}
          page={paging.page - 1}
          rowsPerPage={paging.pageSize}
          rowsPerPageOptions={paging.pageSizes}
          onPageChange={(_, zeroBased) => paging.onPageChange(zeroBased + 1)}
          onRowsPerPageChange={(event) =>
            paging.onPageSizeChange?.(Number(event.target.value))
          }
          labelRowsPerPage="Rows per page"
        />
      ) : null}
    </Paper>
  );
}
