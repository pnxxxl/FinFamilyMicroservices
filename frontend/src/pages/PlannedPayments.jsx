import { useEffect, useState } from "react";
import { api } from "../api/client";
import { formatCurrency, formatDate } from "../utils/format";

const currentMonth = new Date().toISOString().slice(0, 7);
const today = new Date().toISOString().slice(0, 10);

export default function PlannedPayments() {
  const [budgets, setBudgets] = useState([]);
  const [payments, setPayments] = useState([]);
  const [reminders, setReminders] = useState([]);
  const [budgetForm, setBudgetForm] = useState({ category: "Продукты", month: currentMonth, limitAmount: "" });
  const [paymentForm, setPaymentForm] = useState({ title: "", category: "Продукты", amount: "", dueDate: today });
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");

  async function refresh() {
    const results = await Promise.allSettled([api.budgets(), api.payments(), api.reminders()]);
    if (results[0].status === "fulfilled") setBudgets(results[0].value);
    if (results[1].status === "fulfilled") setPayments(results[1].value);
    if (results[2].status === "fulfilled") setReminders(results[2].value);
    const failed = results.find((result) => result.status === "rejected");
    if (failed) setError(failed.reason.message);
    else setError("");
  }

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 3000);
    return () => clearInterval(timer);
  }, []);

  async function saveBudget(event) {
    event.preventDefault();
    setNotice("");
    try {
      await api.saveBudget({ ...budgetForm, limitAmount: Number(budgetForm.limitAmount) });
      setBudgetForm((form) => ({ ...form, limitAmount: "" }));
      setNotice("Лимит бюджета сохранён.");
      await refresh();
    } catch (err) { setError(err.message); }
  }

  async function createPayment(event) {
    event.preventDefault();
    setNotice("");
    try {
      await api.createPayment({ ...paymentForm, amount: Number(paymentForm.amount) });
      setPaymentForm((form) => ({ ...form, title: "", amount: "" }));
      setNotice("Платёж запланирован. Напоминание появится после обработки события.");
      await refresh();
    } catch (err) { setError(err.message); }
  }

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-head"><h1>Плановые платежи</h1></div>
        <p>Задайте месячный лимит для категории, затем запланируйте платёж. Сумма резервируется в бюджете, а напоминание создаётся автоматически.</p>
      </section>

      <section className="content-grid two-columns">
        <div className="panel">
          <div className="section-head"><h2>Бюджет на месяц</h2></div>
          <form className="form-stack" onSubmit={saveBudget}>
            <input className="input" required maxLength="100" placeholder="Категория" value={budgetForm.category}
              onChange={(e) => setBudgetForm({ ...budgetForm, category: e.target.value })} />
            <input className="input" required type="month" value={budgetForm.month}
              onChange={(e) => setBudgetForm({ ...budgetForm, month: e.target.value })} />
            <input className="input" required type="number" min="0.01" step="0.01" placeholder="Лимит, ₽" value={budgetForm.limitAmount}
              onChange={(e) => setBudgetForm({ ...budgetForm, limitAmount: e.target.value })} />
            <button className="primary-btn" type="submit">Сохранить лимит</button>
          </form>
        </div>
        <div className="panel">
          <div className="section-head"><h2>Новый платёж</h2></div>
          <form className="form-stack" onSubmit={createPayment}>
            <input className="input" required maxLength="120" placeholder="Например, оплата кружка" value={paymentForm.title}
              onChange={(e) => setPaymentForm({ ...paymentForm, title: e.target.value })} />
            <input className="input" required maxLength="100" placeholder="Категория бюджета" value={paymentForm.category}
              onChange={(e) => setPaymentForm({ ...paymentForm, category: e.target.value })} />
            <input className="input" required type="number" min="0.01" step="0.01" placeholder="Сумма, ₽" value={paymentForm.amount}
              onChange={(e) => setPaymentForm({ ...paymentForm, amount: e.target.value })} />
            <input className="input" required type="date" min={today} value={paymentForm.dueDate}
              onChange={(e) => setPaymentForm({ ...paymentForm, dueDate: e.target.value })} />
            <button className="primary-btn" type="submit">Запланировать</button>
          </form>
        </div>
      </section>

      {(notice || error) && <p className={`status-line ${error ? "error" : ""}`}>{error || notice}</p>}

      <section className="content-grid two-columns">
        <div className="panel">
          <div className="section-head"><h2>Лимиты</h2></div>
          {budgets.length === 0 && <p>Пока нет лимитов.</p>}
          {budgets.map((item) => (
            <div className="metric-card subtle" key={`${item.month}-${item.category}`}>
              <span>{item.category} · {item.month}</span>
              <strong>{formatCurrency(item.remaining)}</strong>
              <small>Свободно из {formatCurrency(item.limitAmount)}; запланировано {formatCurrency(item.reservedAmount)}</small>
            </div>
          ))}
        </div>
        <div className="panel">
          <div className="section-head"><h2>Напоминания</h2></div>
          {reminders.length === 0 && <p>После первого платежа здесь появится напоминание.</p>}
          {reminders.map((item) => (
            <div className="metric-card subtle" key={item.paymentId}>
              <span>{item.title}</span>
              <strong>{formatDate(item.dueDate)}</strong>
              <small>Статус: {item.status === "PLANNED" ? "запланировано" : item.status}</small>
            </div>
          ))}
        </div>
      </section>

      <section className="panel">
        <div className="section-head"><h2>История плановых платежей</h2></div>
        <div className="table-card"><table>
          <thead><tr><th>Название</th><th>Категория</th><th>Сумма</th><th>Дата</th></tr></thead>
          <tbody>{payments.map((item) => (
            <tr key={item.id}><td>{item.title}</td><td>{item.category}</td><td>{formatCurrency(item.amount)}</td><td>{formatDate(item.dueDate)}</td></tr>
          ))}</tbody>
        </table></div>
      </section>
    </div>
  );
}
