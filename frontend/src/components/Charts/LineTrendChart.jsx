import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { formatCurrency } from "../../utils/format";

export default function LineTrendChart({ data, mode }) {
  return (
    <div className="chart-box">
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d9dfeb" />
          <XAxis dataKey="period" tick={{ fontSize: 12 }} />
          <YAxis tickFormatter={(value) => `${Math.round(value / 1000)}k`} />
          <Tooltip formatter={(value) => formatCurrency(value)} />
          <Legend />
          {mode !== "income" && <Line type="monotone" dataKey="expense" stroke="#fd7a4d" strokeWidth={3} />}
          {mode !== "expense" && <Line type="monotone" dataKey="income" stroke="#4a7cf7" strokeWidth={3} />}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
