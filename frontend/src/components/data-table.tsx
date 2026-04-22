"use client";

type DataTableProps = {
  columns: string[];
  rows: Record<string, unknown>[];
};

export function DataTable({ columns, rows }: DataTableProps) {
  if (!rows.length) {
    return <div className="rounded-3xl border border-dashed border-ink/20 bg-mist p-6 text-sm text-ink/70">No rows returned.</div>;
  }

  return (
    <div className="overflow-hidden rounded-[28px] border border-ink/10 bg-white">
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead className="bg-mist text-left text-xs uppercase tracking-[0.18em] text-ink/60">
            <tr>
              {columns.map((column) => (
                <th key={column} className="px-4 py-3 font-semibold">
                  {column.replaceAll("_", " ")}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, rowIndex) => (
              <tr key={rowIndex} className="border-t border-ink/6">
                {columns.map((column) => (
                  <td key={`${rowIndex}-${column}`} className="px-4 py-3 text-ink/80">
                    {String(row[column] ?? "")}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
