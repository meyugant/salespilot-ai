import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from "recharts";
import Card from "../ui/Card.jsx";

const COLORS = {
  High: "#ef4444",
  Medium: "#f59e0b",
  Low: "#94a3b8",
};

export default function PriorityChart({ high, medium, low }) {
  const data = [
    { name: "High", count: high },
    { name: "Medium", count: medium },
    { name: "Low", count: low },
  ];

  return (
    <Card>
      <h3 className="text-sm font-semibold text-slate-900 mb-4">Lead Distribution</h3>
      <ResponsiveContainer width="100%" height={220}>
        <BarChart data={data} layout="vertical" margin={{ left: 10, right: 20 }}>
          <CartesianGrid strokeDasharray="3 3" horizontal={false} stroke="#e2e8f0" />
          <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12, fill: "#64748b" }} />
          <YAxis
            type="category"
            dataKey="name"
            width={70}
            tick={{ fontSize: 13, fill: "#334155" }}
          />
          <Tooltip
            cursor={{ fill: "#f1f5f9" }}
            contentStyle={{ borderRadius: 8, border: "1px solid #e2e8f0", fontSize: 13 }}
          />
          <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={28}>
            {data.map((entry) => (
              <Cell key={entry.name} fill={COLORS[entry.name]} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </Card>
  );
}
