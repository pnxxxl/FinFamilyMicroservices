import { useState } from "react";
import { api } from "../api/client";
import DonutChart from "../components/Charts/DonutChart";
import Modal from "../components/Modal";
import { useAppData } from "../contexts/AppDataContext";
import { formatCurrency, formatDate } from "../utils/format";

const today = () => new Date().toISOString().slice(0, 10);

export default function Family() {
  const { data, loading, error, refresh } = useAppData();
  const family = data?.profile?.family;
  const familyTransactions = data?.transactions?.family || [];
  const familyGoals = data?.goals?.family || [];
  const categories = data?.categories?.family_expense || [];
  const members = family?.memberships || [];
  const wallets = data?.wallets || [];
  const familyWalletBalance = data?.family_wallet?.balance || 0;
  const currentUserId = data?.profile?.user?.id;

  const [activeTab, setActiveTab] = useState("expenses");
  const [modal, setModal] = useState(null);
  const [message, setMessage] = useState("");
  const [deleteCandidate, setDeleteCandidate] = useState(null);
  const [familyForm, setFamilyForm] = useState({ name: "", invite_code: "" });
  const [transferForm, setTransferForm] = useState({ amount: "", wallet_type: "card" });
  const [goalTopUp, setGoalTopUp] = useState({ goal: null, amount: "" });
  const [newCategoryName, setNewCategoryName] = useState("");
  const [categoryModalOpen, setCategoryModalOpen] = useState(false);
  const [expenseForm, setExpenseForm] = useState({
    amount: "",
    category: "",
    transaction_date: today(),
    spent_by: "",
    payment_source: "family",
    comment: "",
  });
  const [goalForm, setGoalForm] = useState({ name: "", target_amount: "", due_date: "" });

  async function run(action, successMessage) {
    try {
      await action();
      await refresh();
      setMessage(successMessage);
      setModal(null);
    } catch (err) {
      setMessage(err.message);
    }
  }

  function walletName(type) {
    return wallets.find((wallet) => wallet.wallet_type === type)?.name || type;
  }

  function requestDeleteExpense(item) {
    if (item.owner !== currentUserId && item.spent_by !== currentUserId) {
      setDeleteCandidate({ item, forbidden: true });
      return;
    }
    setDeleteCandidate({ item, forbidden: false });
  }

  async function createFamilyCategory() {
    if (!newCategoryName.trim()) {
      setMessage("Введите название категории.");
      return;
    }
    try {
      const category = await api.createCategory({
        name: newCategoryName.trim(),
        category_type: "expense",
        space_type: "family",
      });
      setNewCategoryName("");
      setCategoryModalOpen(false);
      setExpenseForm((current) => ({ ...current, category: String(category.id) }));
      setMessage("Категория добавлена.");
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  function saveFamilyExpense() {
    if (!expenseForm.amount || Number(expenseForm.amount) <= 0) {
      setMessage("Введите сумму больше нуля.");
      return;
    }
    if (!expenseForm.category) {
      setMessage("Вы забыли выбрать категорию.");
      return;
    }
    if (!expenseForm.spent_by) {
      setMessage("Выберите участника, который потратил деньги.");
      return;
    }
    if (!expenseForm.payment_source) {
      setMessage("Выберите, откуда списать деньги.");
      return;
    }
    const useFamilyWallet = expenseForm.payment_source === "family";
    const walletId = useFamilyWallet ? null : Number(expenseForm.payment_source);
    run(
      () =>
        api.createTransaction({
          ...expenseForm,
          category: Number(expenseForm.category),
          spent_by: Number(expenseForm.spent_by),
          wallet: walletId,
          use_family_wallet: useFamilyWallet,
          space_type: "family",
          transaction_type: "expense",
        }),
      "Семейный расход добавлен."
    );
  }

  if (loading) return <div className="panel">Загрузка семейного бюджета...</div>;

  if (!family) {
    return (
      <div className="page-grid">
        <div className="panel empty-state">
          <p>Семейное пространство пока не подключено</p>
          <div className="button-row">
            <button className="primary-btn" onClick={() => setModal("createFamily")}>Создать семью</button>
            <button className="secondary-btn" onClick={() => setModal("joinFamily")}>Вступить по коду</button>
          </div>
        </div>

        {modal === "createFamily" && (
          <Modal title="Создать семью" onClose={() => setModal(null)}>
            <div className="form-stack">
              <input className="input" placeholder="Название семьи" value={familyForm.name} onChange={(event) => setFamilyForm((current) => ({ ...current, name: event.target.value }))} />
              <button className="primary-btn" onClick={() => run(() => api.createFamily({ name: familyForm.name }), "Семья создана.")}>Создать</button>
            </div>
          </Modal>
        )}

        {modal === "joinFamily" && (
          <Modal title="Вступить в семью" onClose={() => setModal(null)}>
            <div className="form-stack">
              <input className="input" placeholder="Код приглашения" value={familyForm.invite_code} onChange={(event) => setFamilyForm((current) => ({ ...current, invite_code: event.target.value }))} />
              <button className="primary-btn" onClick={() => run(() => api.joinFamily({ invite_code: familyForm.invite_code }), "Вы вступили в семью.")}>Присоединиться</button>
            </div>
          </Modal>
        )}
      </div>
    );
  }

  const byParticipant = members.map((member) => ({
    name: member.user.first_name,
    total: familyTransactions
      .filter((item) => item.spent_by === member.user.id)
      .reduce((sum, item) => sum + Number(item.amount), 0),
  }));
  const total = familyTransactions.reduce((sum, item) => sum + Number(item.amount), 0);

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-head spread">
          <div>
            <div className="eyebrow">Семейное пространство</div>
            <h1>Семейный бюджет: {family.name}</h1>
          </div>
          <div className="segmented">
            <button className={activeTab === "expenses" ? "active" : ""} onClick={() => setActiveTab("expenses")}>Расходы</button>
            <button className={activeTab === "accounts" ? "active" : ""} onClick={() => setActiveTab("accounts")}>Семейные счета и цели</button>
          </div>
        </div>
      </section>

      {(message || error) && <p className={`status-line ${error ? "error" : ""}`}>{message || error}</p>}

      {activeTab === "expenses" ? (
        <section className="content-grid two-columns">
          <div className="panel">
            <div className="section-head spread">
              <h2>Семейные расходы</h2>
              <button className="primary-btn" onClick={() => setExpenseForm((current) => ({ ...current, spent_by: members[0] ? String(members[0].user.id) : "" }))}>+ Добавить семейный расход</button>
            </div>

            <div className="form-strip">
              <input className="input" placeholder="Сумма" value={expenseForm.amount} onChange={(event) => setExpenseForm((current) => ({ ...current, amount: event.target.value }))} />
              <select className="select" value={expenseForm.category} onChange={(event) => setExpenseForm((current) => ({ ...current, category: event.target.value }))}>
                <option value="">Категория</option>
                {categories.map((category) => <option key={category.id} value={category.id}>{category.name}</option>)}
              </select>
              <button className="secondary-btn" onClick={() => setCategoryModalOpen(true)}>Новая категория</button>
              <input className="input" type="date" value={expenseForm.transaction_date} onChange={(event) => setExpenseForm((current) => ({ ...current, transaction_date: event.target.value }))} />
              <select className="select" value={expenseForm.spent_by} onChange={(event) => setExpenseForm((current) => ({ ...current, spent_by: event.target.value }))}>
                <option value="">Кто потратил</option>
                {members.map((member) => <option key={member.id} value={member.user.id}>{member.user.first_name}</option>)}
              </select>
              <select className="select" value={expenseForm.payment_source} onChange={(event) => setExpenseForm((current) => ({ ...current, payment_source: event.target.value }))}>
                <option value="family">Семейный счет</option>
                {wallets.map((wallet) => <option key={wallet.id} value={wallet.id}>{wallet.name}</option>)}
              </select>
              <input className="input wide" placeholder="Комментарий" value={expenseForm.comment} onChange={(event) => setExpenseForm((current) => ({ ...current, comment: event.target.value }))} />
              <button className="primary-btn" onClick={saveFamilyExpense}>Сохранить</button>
            </div>

            <div className="table-card">
              <table>
                <thead>
                  <tr>
                    <th>Дата</th>
                    <th>Сумма</th>
                    <th>Категория</th>
                    <th>Кто потратил</th>
                    <th>Откуда списано</th>
                    <th>Комментарий</th>
                    <th>Действия</th>
                  </tr>
                </thead>
                <tbody>
                  {familyTransactions.map((item) => (
                    <tr key={item.id}>
                      <td>{formatDate(item.transaction_date)}</td>
                      <td>{formatCurrency(item.amount)}</td>
                      <td>{item.category_name || "Категория"}</td>
                      <td>{item.spent_by_name || "-"}</td>
                      <td>{item.use_family_wallet ? "Семейный счет" : item.wallet_name || "-"}</td>
                      <td>{item.comment || "-"}</td>
                      <td className="action-cell">
                        <button className="table-btn danger" onClick={() => requestDeleteExpense(item)}>Удалить</button>
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr><td colSpan="7">Всего семейных расходов: {formatCurrency(total)}</td></tr>
                </tfoot>
              </table>
            </div>
          </div>

          <div className="panel">
            <div className="section-head"><h2>Расходы по участникам</h2></div>
            <DonutChart data={byParticipant} />
          </div>
        </section>
      ) : (
        <section className="content-grid two-columns">
          <div className="panel">
            <div className="section-head"><h2>Общий семейный счёт</h2></div>
            <div className="metric-card accent large">
              <span>Текущий баланс</span>
              <strong>{formatCurrency(familyWalletBalance)}</strong>
            </div>
            <div className="button-row">
              <button className="primary-btn" onClick={() => { setTransferForm({ amount: "", wallet_type: "card" }); setModal("familyDeposit"); }}>Пополнить</button>
              <button className="secondary-btn" onClick={() => { setTransferForm({ amount: "", wallet_type: "card" }); setModal("familyWithdraw"); }}>Снять</button>
            </div>
          </div>

          <div className="panel">
            <div className="section-head spread">
              <h2>Семейные цели</h2>
            </div>
            <div className="form-strip">
              <input className="input" placeholder="Название" value={goalForm.name} onChange={(event) => setGoalForm((current) => ({ ...current, name: event.target.value }))} />
              <input className="input" placeholder="Целевая сумма" value={goalForm.target_amount} onChange={(event) => setGoalForm((current) => ({ ...current, target_amount: event.target.value }))} />
              <input className="input" type="date" value={goalForm.due_date} onChange={(event) => setGoalForm((current) => ({ ...current, due_date: event.target.value }))} />
              <button className="primary-btn" onClick={() => run(() => api.createGoal({ ...goalForm, space_type: "family" }), "Семейная цель создана.")}>Создать</button>
            </div>
            <div className="goal-stack">
              {familyGoals.map((goal) => {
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
                      <button className="secondary-btn" onClick={() => { setGoalTopUp({ goal, amount: "" }); setModal("goalTopUp"); }}>Пополнить</button>
                      <button className="ghost-btn" onClick={() => run(() => api.deleteGoal(goal.id), "Семейная цель удалена.")}>Удалить</button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      )}

      {deleteCandidate && (
        <Modal title={deleteCandidate.forbidden ? "Нельзя удалить расход" : "Удалить расход?"} onClose={() => setDeleteCandidate(null)}>
          <div className="form-stack">
            <p className="modal-text">
              {deleteCandidate.forbidden
                ? "Вы не можете удалить расход другого участника."
                : `Точно удалить семейный расход на ${formatCurrency(deleteCandidate.item.amount)}?`}
            </p>
            <div className="button-row">
              <button className="ghost-btn" onClick={() => setDeleteCandidate(null)}>
                {deleteCandidate.forbidden ? "Понятно" : "Отмена"}
              </button>
              {!deleteCandidate.forbidden && (
                <button
                  className="primary-btn"
                  onClick={() => {
                    const transactionId = deleteCandidate.item.id;
                    setDeleteCandidate(null);
                    run(() => api.deleteTransaction(transactionId), "Семейный расход удалён.");
                  }}
                >
                  Удалить
                </button>
              )}
            </div>
          </div>
        </Modal>
      )}

      {categoryModalOpen && (
        <Modal title="Новая семейная категория" onClose={() => setCategoryModalOpen(false)}>
          <div className="form-stack">
            <input
              className="input"
              placeholder="Название категории"
              value={newCategoryName}
              onChange={(event) => setNewCategoryName(event.target.value)}
            />
            <button className="primary-btn" onClick={createFamilyCategory}>Добавить</button>
          </div>
        </Modal>
      )}

      {modal === "familyDeposit" && (
        <Modal title="Пополнить семейный счёт" onClose={() => setModal(null)}>
          <div className="form-stack">
            <select className="select" value={transferForm.wallet_type} onChange={(event) => setTransferForm((current) => ({ ...current, wallet_type: event.target.value }))}>
              <option value="card">Карта</option>
              <option value="cash">Наличные</option>
              <option value="savings">Сберегательный счёт</option>
            </select>
            <input className="input" placeholder="Сумма" value={transferForm.amount} onChange={(event) => setTransferForm((current) => ({ ...current, amount: event.target.value }))} />
            <button className="primary-btn" onClick={() => run(() => api.transfer({ transfer_type: "family_deposit", amount: transferForm.amount, source_wallet_type: transferForm.wallet_type, source_wallet: walletName(transferForm.wallet_type), destination_wallet: "Семейный счёт" }), "Семейный счёт пополнен.")}>Пополнить</button>
          </div>
        </Modal>
      )}

      {modal === "familyWithdraw" && (
        <Modal title="Снять с семейного счёта" onClose={() => setModal(null)}>
          <div className="form-stack">
            <select className="select" value={transferForm.wallet_type} onChange={(event) => setTransferForm((current) => ({ ...current, wallet_type: event.target.value }))}>
              <option value="card">Карта</option>
              <option value="cash">Наличные</option>
            </select>
            <input className="input" placeholder="Сумма" value={transferForm.amount} onChange={(event) => setTransferForm((current) => ({ ...current, amount: event.target.value }))} />
            <button className="primary-btn" onClick={() => run(() => api.transfer({ transfer_type: "family_withdraw", amount: transferForm.amount, destination_wallet_type: transferForm.wallet_type, source_wallet: "Семейный счёт", destination_wallet: walletName(transferForm.wallet_type) }), "Средства переведены.")}>Снять</button>
          </div>
        </Modal>
      )}

      {modal === "goalTopUp" && goalTopUp.goal && (
        <Modal title={`Пополнить цель: ${goalTopUp.goal.name}`} onClose={() => setModal(null)}>
          <div className="form-stack">
            <input className="input" placeholder="Сумма" value={goalTopUp.amount} onChange={(event) => setGoalTopUp((current) => ({ ...current, amount: event.target.value }))} />
            <button className="primary-btn" onClick={() => run(() => api.transfer({ transfer_type: "goal", amount: goalTopUp.amount, goal_id: goalTopUp.goal.id, goal_name: goalTopUp.goal.name, source_wallet: "Сберегательный счёт", destination_wallet: "Семейная цель" }), "Вклад сохранён.")}>Пополнить</button>
          </div>
        </Modal>
      )}
    </div>
  );
}
