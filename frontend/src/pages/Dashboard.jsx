import { ArrowLeft, ArrowRight, PiggyBank } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import DonutChart from "../components/Charts/DonutChart";
import { useAppData } from "../contexts/AppDataContext";
import { formatCurrency, percentage } from "../utils/format";

function monthLabel(value) {
  if (!value) return "";
  return new Intl.DateTimeFormat("ru-RU", { month: "long", year: "numeric" }).format(new Date(value));
}

export default function Dashboard() {
  const { loading, error } = useAppData();
  const [monthOffset, setMonthOffset] = useState(0);
  const [dashboard, setDashboard] = useState(null);

  useEffect(() => {
    api.dashboard(monthOffset).then(setDashboard).catch(() => {});
  }, [monthOffset]);

  const total = Number(dashboard?.total_expenses || 0);
  const topCategories = dashboard?.top_categories || [];
  const chartData = topCategories.map((item) => ({ name: item.category__name, total: Number(item.total) }));

  if (loading && !dashboard) return <div className="panel">Загрузка данных...</div>;

  return (
    <div className="page-grid">
      <section className="hero-panel">
        <div className="hero-header">
          <div>
            <div className="eyebrow">Dashboard</div>
            <h1>Расходы за {monthLabel(dashboard?.current_month)}</h1>
          </div>
          <div className="month-nav">
            <button className="icon-btn" onClick={() => setMonthOffset((value) => value - 1)}><ArrowLeft size={18} /></button>
            <button className="ghost-btn" onClick={() => setMonthOffset(0)}>Текущий месяц</button>
            <button className="icon-btn" onClick={() => setMonthOffset((value) => value + 1)}><ArrowRight size={18} /></button>
          </div>
        </div>

        <div className="dashboard-grid">
          <div className="metric-card accent">
            <span>Общая сумма расходов</span>
            <strong>{formatCurrency(total)}</strong>
            <small>Всего потрачено за месяц</small>
          </div>
          <div className="metric-card subtle">
            <span>Семейный бюджет</span>
            <strong>{dashboard?.family_name || "Семья не подключена"}</strong>
            <small>{formatCurrency(dashboard?.family_total || 0)} за месяц</small>
            <Link to="/family" className="text-link">Перейти к семейным расходам</Link>
          </div>
        </div>
        {error && <p className="status-line error">{error}</p>}
      </section>

      <section className="content-grid two-columns">
        <div className="panel">
          <div className="section-head">
            <h2>Структура расходов</h2>
          </div>
          {chartData.length ? (
            <DonutChart data={chartData} />
          ) : (
            <div className="empty-state">
              <PiggyBank size={40} />
              <p>В этом месяце у вас пока не было расходов</p>
              <Link to="/expenses" className="primary-btn">Добавить расход</Link>
            </div>
          )}
        </div>

        <div className="panel">
          <div className="section-head">
            <h2>Топ-5 категорий</h2>
          </div>
          <div className="list-table">
            {topCategories.map((item) => (
              <div key={item.category__name} className="list-row">
                <span>{item.category__name}</span>
                <span>{formatCurrency(item.total)}</span>
                <span>{percentage(item.total, total)}%</span>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
