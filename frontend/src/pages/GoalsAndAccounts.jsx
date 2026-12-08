import { useState } from "react";
import { api } from "../api/client";
import Modal from "../components/Modal";
import { useAppData } from "../contexts/AppDataContext";
import { formatCurrency, formatDate } from "../utils/format";

export default function GoalsAndAccounts() {
  const { data, loading, error, refresh } = useAppData();
  const wallets = data?.wallets || [];
  const transfers = data?.transfers || [];
  const goals = data?.goals?.personal || [];
  const savings = wallets.find((wallet) => wallet.wallet_type === "savings");
  const [message, setMessage] = useState("");
  const [goalForm, setGoalForm] = useState({ name: "", target_amount: "", due_date: "" });
  const [deposit, setDeposit] = useState({ source: "cash", amount: "" });
  const [withdraw, setWithdraw] = useState({ destination: "card", amount: "" });
  const [goalTopUp, setGoalTopUp] = useState({ goal: null, amount: "" });

  async function runAction(action) {
    try {
      await action();
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function createGoal() {
    await runAction(async () => {
      await api.createGoal({ ...goalForm, space_type: "personal" });
      setGoalForm({ name: "", target_amount: "", due_date: "" });
      setMessage("Цель создана.");
    });
  }

  async function transferToSavings() {
    await runAction(async () => {
      await api.transfer({
        transfer_type: "deposit",
        amount: deposit.amount,
        source_wallet_type: deposit.source,
        destination_wallet_type: "savings",
        source_wallet: wallets.find((wallet) => wallet.wallet_type === deposit.source)?.name || "",
        destination_wallet: "Сберегательный счёт",
      });
      setDeposit({ ...deposit, amount: "" });
      setMessage("Счёт пополнен.");
    });
  }

  async function withdrawFromSavings() {
    await runAction(async () => {
      await api.transfer({
        transfer_type: "withdraw",
        amount: withdraw.amount,
        source_wallet_type: "savings",
        destination_wallet_type: withdraw.destination,
        source_wallet: "Сберегательный счёт",
        destination_wallet: wallets.find((wallet) => wallet.wallet_type === withdraw.destination)?.name || "",
      });
      setWithdraw({ ...withdraw, amount: "" });
      setMessage("Средства сняты.");
    });
  }

  async function topUpGoal() {
    if (!goalTopUp.goal) return;
    await runAction(async () => {
      await api.transfer({
        transfer_type: "goal",
        amount: goalTopUp.amount,
        goal_id: goalTopUp.goal.id,
        goal_name: goalTopUp.goal.name,
        source_wallet: "Сберегательный счёт",
        destination_wallet: "Цель",
      });
      setGoalTopUp({ goal: null, amount: "" });
      setMessage("Цель пополнена.");
    });
  }

  async function deleteGoal(id) {
    await runAction(async () => {
      await api.deleteGoal(id);
      setMessage("Цель удалена.");
    });
  }

  if (loading) return <div className="panel">Загрузка счетов...</div>;

  return (
    <div className="page-grid">
      <section className="content-grid two-columns">
        <div className="panel">
          <div className="section-head">
            <h1>Сберегательный счёт</h1>
          </div>
          <div className="metric-card accent large">
            <span>Текущий баланс</span>
            <strong>{formatCurrency(savings?.balance || 0)}</strong>
          </div>
          <div className="dual-form">
            <div className="subpanel">
              <h3>Пополнить</h3>
              <select className="select" value={deposit.source} onChange={(event) => setDeposit((current) => ({ ...current, source: event.target.value }))}>
                <option value="cash">Наличные</option>
                <option value="card">Карта</option>
              </select>
              <input className="input" placeholder="Сумма перевода" value={deposit.amount} onChange={(event) => setDeposit((current) => ({ ...current, amount: event.target.value }))} />
              <button className="primary-btn" onClick={transferToSavings}>Перевести</button>
            </div>
            <div className="subpanel">
              <h3>Снять</h3>
              <select className="select" value={withdraw.destination} onChange={(event) => setWithdraw((current) => ({ ...current, destination: event.target.value }))}>
                <option value="cash">Наличные</option>
                <option value="card">Карта</option>
              </select>
              <input className="input" placeholder="Сумма снятия" value={withdraw.amount} onChange={(event) => setWithdraw((current) => ({ ...current, amount: event.target.value }))} />
              <button className="secondary-btn" onClick={withdrawFromSavings}>Снять</button>
            </div>
          </div>
        </div>

        <div className="panel">
          <div className="section-head spread">
            <h2>Мои финансовые цели</h2>
          </div>
          <div className="form-strip">
            <input className="input" placeholder="Название цели" value={goalForm.name} onChange={(event) => setGoalForm((current) => ({ ...current, name: event.target.value }))} />
            <input className="input" placeholder="Целевая сумма" value={goalForm.target_amount} onChange={(event) => setGoalForm((current) => ({ ...current, target_amount: event.target.value }))} />
            <input className="input" type="date" value={goalForm.due_date} onChange={(event) => setGoalForm((current) => ({ ...current, due_date: event.target.value }))} />
            <button className="primary-btn" onClick={createGoal}>Создать</button>
          </div>
          <div className="goal-stack">
            {goals.map((goal) => {
              const progress = Math.min(100, Math.round((Number(goal.saved_amount) / Number(goal.target_amount)) * 100));
              return (
                <div key={goal.id} className="goal-card">
                  <div className="goal-head">
                    <div>
                      <strong>{goal.name}</strong>
                      <span>{formatCurrency(goal.target_amount)}</span>
                    </div>
                    <span>{progress}%</span>
                  </div>
                  <div className="progress-bar"><span style={{ width: `${progress}%` }} /></div>
                  <div className="goal-meta">
                    <span>Накоплено {formatCurrency(goal.saved_amount)}</span>
                    <span>Срок: {formatDate(goal.due_date)}</span>
                  </div>
                  <div className="button-row">
                    <button className="secondary-btn" onClick={() => setGoalTopUp({ goal, amount: "" })}>Пополнить цель</button>
                    <button className="ghost-btn" onClick={() => deleteGoal(goal.id)}>Удалить цель</button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {(message || error) && <p className={`status-line ${error ? "error" : ""}`}>{message || error}</p>}

      <section className="panel">
        <div className="section-head">
          <h2>История операций со счетами</h2>
        </div>
        <div className="table-card">
          <table>
            <thead>
              <tr>
                <th>Дата</th>
                <th>Тип операции</th>
                <th>Сумма</th>
                <th>Откуда</th>
                <th>Куда</th>
                <th>Цель</th>
              </tr>
            </thead>
            <tbody>
              {transfers.map((transfer) => (
                <tr key={transfer.id}>
                  <td>{formatDate(transfer.created_at)}</td>
                  <td>{transfer.transfer_type_display}</td>
                  <td>{formatCurrency(transfer.amount)}</td>
                  <td>{transfer.source_wallet || "-"}</td>
                  <td>{transfer.destination_wallet || "-"}</td>
                  <td>{transfer.goal_name || "-"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {goalTopUp.goal && (
        <Modal title={`Пополнить цель: ${goalTopUp.goal.name}`} onClose={() => setGoalTopUp({ goal: null, amount: "" })}>
          <div className="form-stack">
            <input
              className="input"
              placeholder="Сумма"
              value={goalTopUp.amount}
              onChange={(event) => setGoalTopUp((current) => ({ ...current, amount: event.target.value }))}
            />
            <div className="button-row">
              <button className="ghost-btn" onClick={() => setGoalTopUp({ goal: null, amount: "" })}>Отмена</button>
              <button className="primary-btn" onClick={topUpGoal}>Пополнить</button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}
