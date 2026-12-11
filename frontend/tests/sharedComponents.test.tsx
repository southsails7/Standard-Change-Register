import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { DataTable, type Column } from "../src/components/DataTable";
import { PageHeader } from "../src/components/PageHeader";
import { QueryStatus } from "../src/components/QueryState";
import { pluralise, positiveInt } from "../src/utils/numbers";

interface Row {
  id: number;
  name: string;
}

const COLUMNS: Column<Row>[] = [
  { header: "ID", render: (row) => row.id },
  { header: "Name", render: (row) => row.name, nowrap: true },
];
const ROWS: Row[] = [
  { id: 1, name: "Case Portal" },
  { id: 2, name: "Payments" },
];

describe("DataTable", () => {
  it("renders a labelled table with a header and one row per item", () => {
    render(
      <DataTable
        label="Products"
        columns={COLUMNS}
        rows={ROWS}
        rowKey={(row) => row.id}
      />,
    );

    const table = screen.getByRole("table", { name: "Products" });
    expect(
      within(table)
        .getAllByRole("columnheader")
        .map((cell) => cell.textContent),
    ).toEqual(["ID", "Name"]);
    expect(within(table).getAllByRole("row")).toHaveLength(3);
    expect(within(table).getByText("Payments")).toBeInTheDocument();
  });

  it("marks the selected row", () => {
    render(
      <DataTable
        label="Products"
        columns={COLUMNS}
        rows={ROWS}
        rowKey={(row) => row.id}
        isSelected={(row) => row.id === 2}
      />,
    );

    const selected = screen.getByText("Payments").closest("tr");
    expect(selected).toHaveClass("Mui-selected");
    expect(screen.getByText("Case Portal").closest("tr")).not.toHaveClass("Mui-selected");
  });

  it("reports 1-based page changes", () => {
    const onPageChange = vi.fn();
    render(
      <DataTable
        label="Products"
        columns={COLUMNS}
        rows={ROWS}
        rowKey={(row) => row.id}
        paging={{ total: 45, page: 1, pageSize: 20, pageSizes: [20], onPageChange }}
      />,
    );

    expect(screen.getByText("1–20 of 45")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Go to next page" }));
    expect(onPageChange).toHaveBeenCalledWith(2);
  });
});

describe("PageHeader", () => {
  it("shows the h1, the introduction and the action", () => {
    render(
      <PageHeader
        title="Audit log"
        intro="Every action."
        action={<button>Download</button>}
      />,
    );

    expect(
      screen.getByRole("heading", { level: 1, name: "Audit log" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Every action.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Download" })).toBeInTheDocument();
  });
});

describe("QueryStatus", () => {
  it("shows loading, then the error, then nothing", () => {
    const { rerender } = render(<QueryStatus isPending error={null} />);
    expect(screen.getByRole("status")).toHaveTextContent("Loading…");

    rerender(<QueryStatus isPending={false} error={new Error("Server unavailable")} />);
    expect(screen.getByRole("alert")).toHaveTextContent("Server unavailable");

    rerender(<QueryStatus isPending={false} error={null} />);
    expect(screen.queryByRole("status")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});

describe("number helpers", () => {
  it.each([
    ["3", 3],
    ["0", null],
    ["-2", null],
    ["1.5", null],
    ["abc", null],
    [null, null],
  ])("positiveInt(%s) is %s", (value, expected) => {
    expect(positiveInt(value)).toBe(expected);
  });

  it("pluralises with a regular or irregular plural", () => {
    expect(pluralise(1, "day")).toBe("1 day");
    expect(pluralise(2, "day")).toBe("2 days");
    expect(pluralise(0, "entry", "entries")).toBe("0 entries");
  });
});
