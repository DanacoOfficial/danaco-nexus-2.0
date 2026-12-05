// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-react/src/components/table.tsx
// Responsibility:   Implements table.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { useId, type KeyboardEvent, type ReactNode } from "react";
import { IconArrowDown, IconArrowUp, IconSort } from "@nexus/design-icons/react";
import { cx, type BaseProps } from "../types.ts";
import { Checkbox } from "./checkbox.tsx";
import { Skeleton } from "./skeleton.tsx";

export interface TableColumn<T> {
  key: string;
  label: string;
  /** Pole włącza wyrównanie do prawej i cyfry tabelaryczne. */
  numeric?: boolean;
  sortable?: boolean;
  width?: string;
  render: (row: T) => ReactNode;
}

export interface TableSort {
  key: string;
  direction: "asc" | "desc";
}

export interface TableProps<T> extends BaseProps {
  /** Pole zawiera nazwę dostępną tabeli. */
  label: string;
  columns: readonly TableColumn<T>[];
  rows: readonly T[];
  rowId: (row: T) => string;
  sort?: TableSort;
  onSortChange?: (sort: TableSort) => void;
  selectedIds?: readonly string[];
  onSelectionChange?: (ids: string[]) => void;
  onOpen?: (row: T) => void;
  loading?: boolean;
  /** Pokazywany, gdy nie ma wierszy; zwykle `EmptyState`. */
  empty?: ReactNode;
  density?: "default" | "touch";
}

const SKELETON_ROWS = 4;

function ariaSort(active: boolean, sort: TableSort | undefined, sortable: boolean | undefined) {
  if (active) return sort?.direction === "asc" ? "ascending" : "descending";
  return sortable ? "none" : undefined;
}

function SortIndicator({ sort }: { sort: TableSort | undefined }) {
  if (!sort) return <IconSort size={14} />;
  return sort.direction === "asc" ? <IconArrowUp size={14} /> : <IconArrowDown size={14} />;
}

interface HeadCellProps<T> {
  column: TableColumn<T>;
  sort: TableSort | undefined;
  onSort: (column: TableColumn<T>) => void;
}

function HeadCell<T>({ column, sort, onSort }: HeadCellProps<T>) {
  const active = sort?.key === column.key;
  return (
    <th
      scope="col"
      className="nx-table__head-cell"
      data-numeric={column.numeric ? "" : undefined}
      aria-sort={ariaSort(active, sort, column.sortable)}
      style={column.width ? { inlineSize: column.width } : undefined}
    >
      {column.sortable ? (
        <button
          type="button"
          className="nx-table__sort nx-focusable"
          data-active={active ? "" : undefined}
          onClick={() => {
            onSort(column);
          }}
        >
          {column.label}
          <SortIndicator sort={active ? sort : undefined} />
        </button>
      ) : (
        column.label
      )}
    </th>
  );
}

interface HeadProps<T> {
  columns: readonly TableColumn<T>[];
  sort: TableSort | undefined;
  selectable: boolean;
  allSelected: boolean | "mixed";
  onToggleAll: (checked: boolean) => void;
  onSort: (column: TableColumn<T>) => void;
}

function TableHead<T>({
  columns,
  sort,
  selectable,
  allSelected,
  onToggleAll,
  onSort,
}: HeadProps<T>) {
  return (
    <thead className="nx-table__head">
      <tr className="nx-table__head-row">
        {selectable ? (
          <th scope="col" className="nx-table__head-cell nx-table__select-cell">
            <Checkbox
              checked={allSelected}
              onChange={onToggleAll}
              ariaLabel="Zaznacz wszystkie wiersze"
            />
          </th>
        ) : null}
        {columns.map((column) => (
          <HeadCell key={column.key} column={column} sort={sort} onSort={onSort} />
        ))}
      </tr>
    </thead>
  );
}

interface RowProps<T> {
  id: string;
  row: T;
  rowKey: string;
  position: number;
  columns: readonly TableColumn<T>[];
  selectable: boolean;
  selected: boolean;
  onSelect: (rowKey: string, checked: boolean) => void;
  onOpen: ((row: T) => void) | undefined;
}

function TableRow<T>({
  id,
  row,
  rowKey,
  position,
  columns,
  selectable,
  selected,
  onSelect,
  onOpen,
}: RowProps<T>) {
  const onKeyDown = (event: KeyboardEvent) => {
    if (event.key === "Enter" && onOpen) onOpen(row);
    if (event.key === " " && selectable) {
      event.preventDefault();
      onSelect(rowKey, !selected);
    }
  };
  return (
    <tr
      id={id}
      className="nx-table__row"
      aria-rowindex={position}
      aria-selected={selectable ? selected : undefined}
      tabIndex={onOpen ? 0 : undefined}
      onKeyDown={onKeyDown}
      onDoubleClick={() => onOpen?.(row)}
    >
      {selectable ? (
        <td className="nx-table__cell nx-table__select-cell">
          <Checkbox
            checked={selected}
            onChange={(checked) => {
              onSelect(rowKey, checked);
            }}
            ariaLabel={`Zaznacz wiersz ${String(position)}`}
          />
        </td>
      ) : null}
      {columns.map((column) => (
        <td
          key={column.key}
          className="nx-table__cell"
          data-numeric={column.numeric ? "" : undefined}
        >
          {column.render(row)}
        </td>
      ))}
    </tr>
  );
}

function SkeletonRows({
  columns,
  selectable,
}: {
  columns: readonly { key: string }[];
  selectable: boolean;
}) {
  return (
    <>
      {Array.from({ length: SKELETON_ROWS }, (_, index) => (
        <tr key={index} className="nx-table__row">
          {selectable ? <td className="nx-table__cell" /> : null}
          {columns.map((column) => (
            <td key={column.key} className="nx-table__cell">
              <Skeleton />
            </td>
          ))}
        </tr>
      ))}
    </>
  );
}

interface TableState<T> {
  selectable: boolean;
  selected: ReadonlySet<string>;
  allSelected: boolean | "mixed";
  setSelected: (rowKey: string, checked: boolean) => void;
  toggleAll: (checked: boolean) => void;
  onSort: (column: TableColumn<T>) => void;
}

/** Hook obsługuje zaznaczanie wierszy i przełączanie kierunku sortowania. */
function useTableState<T>(props: TableProps<T>): TableState<T> {
  const { rows, rowId, sort, onSortChange, selectedIds, onSelectionChange } = props;
  const selectable = Boolean(selectedIds && onSelectionChange);
  const selected = new Set(selectedIds);
  const allSelected: boolean | "mixed" =
    rows.length > 0 && selected.size === rows.length ? true : selected.size === 0 ? false : "mixed";
  return {
    selectable,
    selected,
    allSelected,
    setSelected: (rowKey, checked) => {
      const next = new Set(selected);
      if (checked) next.add(rowKey);
      else next.delete(rowKey);
      onSelectionChange?.([...next]);
    },
    toggleAll: (checked) => {
      onSelectionChange?.(checked ? rows.map(rowId) : []);
    },
    onSort: (column) => {
      if (!column.sortable || !onSortChange) return;
      const ascending = sort?.key === column.key && sort.direction === "asc";
      onSortChange({ key: column.key, direction: ascending ? "desc" : "asc" });
    },
  };
}

/** Komponent jest tabelą z sortowaniem i zaznaczaniem; kolumny liczbowe wyrównuje do prawej, a wczytywanie pokazuje
/** przez szkielet. */
export function Table<T>(props: TableProps<T>) {
  const { label, columns, rows, rowId, sort, onOpen, loading = false, empty } = props;
  const { density = "default", className } = props;
  const id = useId();
  const state = useTableState(props);
  const testId = props["data-testid"];

  if (!loading && rows.length === 0 && empty) {
    return (
      <div className={cx("nx-table-wrap", className)} data-testid={testId}>
        {empty}
      </div>
    );
  }
  return (
    <div className={cx("nx-table-wrap", className)} data-testid={testId}>
      <table
        className="nx-table"
        data-density={density}
        aria-label={label}
        aria-busy={loading || undefined}
        aria-rowcount={rows.length}
      >
        <TableHead
          columns={columns}
          sort={sort}
          selectable={state.selectable}
          allSelected={state.allSelected}
          onToggleAll={state.toggleAll}
          onSort={state.onSort}
        />
        <tbody>
          {loading ? (
            <SkeletonRows columns={columns} selectable={state.selectable} />
          ) : (
            rows.map((row, index) => (
              <TableRow
                key={rowId(row)}
                id={`${id}-${String(index)}`}
                row={row}
                rowKey={rowId(row)}
                position={index + 1}
                columns={columns}
                selectable={state.selectable}
                selected={state.selected.has(rowId(row))}
                onSelect={state.setSelected}
                onOpen={onOpen}
              />
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
