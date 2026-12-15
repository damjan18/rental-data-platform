export function Section({ title, note, children }) {
  return (
    <section className="rounded-lg border border-neutral-200 bg-white p-5">
      <h2 className="font-semibold">{title}</h2>
      {note ? <p className="mt-1 text-sm text-neutral-600">{note}</p> : null}
      <div className="mt-4">{children}</div>
    </section>
  );
}

export function Kpi({ label, value, detail }) {
  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4">
      <p className="text-sm text-neutral-600">{label}</p>
      <p className="mt-1 text-2xl font-semibold tabular-nums">{value}</p>
      {detail ? (
        <p className="mt-1 text-xs text-neutral-500">{detail}</p>
      ) : null}
    </div>
  );
}

export function Table({ columns, rows, rowKey }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="border-b border-neutral-200 text-left text-neutral-600">
            {columns.map((c) => (
              <th
                key={c.key}
                className={`py-2 pr-4 font-medium ${c.align === "right" ? "text-right" : ""}`}
              >
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row) => (
            <tr
              key={row[rowKey]}
              className="border-b border-neutral-100 last:border-0"
            >
              {columns.map((c) => (
                <td
                  key={c.key}
                  className={`py-2 pr-4 tabular-nums ${c.align === "right" ? "text-right" : ""}`}
                >
                  {c.format ? c.format(row[c.key]) : row[c.key]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
