import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { formatCurrency } from "../../utils/format";

const COLORS = ["#fd7a4d", "#4a7cf7", "#1bb980", "#f2b134", "#111827", "#e2527a"];

export default function DonutChart({ data, dataKey = "total", nameKey = "name" }) {
  return (
    <div className="chart-box">
      <ResponsiveContainer width="100%" height={280}>
        <PieChart>
          <Pie data={data} innerRadius={72} outerRadius={104} paddingAngle={2} dataKey={dataKey} nameKey={nameKey}>
            {data.map((entry, index) => (
              <Cell key={entry[nameKey] || index} fill={COLORS[index % COLORS.length]} />
            ))}
          </Pie>
          <Tooltip formatter={(value) => formatCurrency(value)} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
