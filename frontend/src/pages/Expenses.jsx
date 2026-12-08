import { Search } from "lucide-react";
import { useMemo, useState } from "react";
import { api } from "../api/client";
import Modal from "../components/Modal";
import { useAppData } from "../contexts/AppDataContext";
import { formatCurrency, formatDate } from "../utils/format";

const defaultForm = {
  amount: "",
  category: "",
  transaction_date: new Date().toISOString().slice(0, 10),
  wallet: "",
  comment: "",
  isFamily: false,
};

function inPeriod(dateValue, period) {
  const current = new Date(dateValue);
  const today = new Date();
  if (period === "today") {
    return current.toDateString() === today.toDateString();
  }
  if (period === "week") {
    return current >= new Date(today.getFullYear(), today.getMonth(), today.getDate() - 6);
  }
  if (period === "month") {
    return current.getMonth() === today.getMonth() && current.getFullYear() === today.getFullYear();
  }
  return true;
}

export default function Expenses() {
  const { data, loading, error, refresh } = useAppData();
  const [query, setQuery] = useState("");
  const [period, setPeriod] = useState("month");
  const [editingId, setEditingId] = useState(null);
  const [message, setMessage] = useState("");
  const [form, setForm] = useState(defaultForm);
  const [deleteCandidate, setDeleteCandidate] = useState(null);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [categoryModalOpen, setCategoryModalOpen] = useState(false);
  const expenses = data?.transactions?.expenses || [];
  const personalCategories = data?.categories?.personal_expense || [];
  const familyCategories = data?.categories?.family_expense || [];
  const wallets = data?.wallets || [];
  const hasFamily = Boolean(data?.profile?.family);
  const categories = form.isFamily ? familyCategories : personalCategories;

  const filtered = useMemo(
    () =>
      expenses.filter((item) => {
        const comment = (item.comment || "").toLowerCase();
        const matchesQuery = comment.includes(query.toLowerCase());
        return matchesQuery && inPeriod(item.transaction_date, period);
      }),
    [expenses, query, period]
  );

  const total = filtered.reduce((sum, item) => sum + Number(item.amount), 0);

  function updateField(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function startEdit(item) {
    setEditingId(item.id);
    setForm({
      amount: item.amount,
      category: String(item.category),
      transaction_date: item.transaction_date,
      wallet: String(item.wallet || ""),
      comment: item.comment || "",
      isFamily: item.space_type === "family",
    });
  }

  async function submitForm() {
    if (!form.amount || Number(form.amount) <= 0) {
      setMessage("Введите сумму больше нуля.");
      return;
    }
    if (!form.category) {
      setMessage("Вы забыли выбрать категорию.");
      return;
    }
    if (!form.wallet && !form.isFamily) {
      setMessage("Выберите счет или карту.");
      return;
    }
    const payload = {
      amount: form.amount,
      category: Number(form.category),
      transaction_date: form.transaction_date,
      wallet: form.wallet ? Number(form.wallet) : null,
      comment: form.comment,
      space_type: form.isFamily ? "family" : "personal",
      transaction_type: "expense",
    };
    try {
      if (editingId) {
        await api.updateTransaction(editingId, payload);
        setMessage("Расход обновлён.");
      } else {
        await api.createTransaction(payload);
        setMessage("Расход добавлен.");
      }
      setForm({ ...defaultForm, wallet: wallets[0] ? String(wallets[0].id) : "" });
      setEditingId(null);
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function createCategory() {
    if (!newCategoryName.trim()) {
      setMessage("Введите название категории.");
      return;
    }
    try {
      const category = await api.createCategory({
        name: newCategoryName.trim(),
        category_type: "expense",
        space_type: form.isFamily ? "family" : "personal",
      });
      setNewCategoryName("");
      setCategoryModalOpen(false);
      setForm((current) => ({ ...current, category: String(category.id) }));
      setMessage("Категория добавлена.");
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  async function deleteItem() {
    if (!deleteCandidate) return;
    try {
      await api.deleteTransaction(deleteCandidate.id);
      setMessage("Расход удалён.");
      setDeleteCandidate(null);
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  if (loading) return <div className="panel">Загрузка расходов...</div>;

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-head spread">
          <div>
            <div className="eyebrow">Личное пространство</div>
            <h1>Мои расходы</h1>
          </div>
        </div>

        <div className="toolbar">
          <div className="segmented">
            <button className={period === "today" ? "active" : ""} onClick={() => setPeriod("today")}>Сегодня</button>
            <button className={period === "week" ? "active" : ""} onClick={() => setPeriod("week")}>Неделя</button>
            <button className={period === "month" ? "active" : ""} onClick={() => setPeriod("month")}>Месяц</button>
            <button className={period === "all" ? "active" : ""} onClick={() => setPeriod("all")}>Все даты</button>
          </div>
          <label className="search-box">
            <Search size={16} />
            <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Поиск по комментарию" />
          </label>
        </div>

        <div className="form-strip">
          <input className="input" placeholder="Сумма" value={form.amount} onChange={(event) => updateField("amount", event.target.value)} />
          <select className="select" value={form.category} onChange={(event) => updateField("category", event.target.value)}>
            <option value="">Категория</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>{category.name}</option>
            ))}
          </select>
          <button className="secondary-btn" onClick={() => setCategoryModalOpen(true)}>Новая категория</button>
          <input className="input" type="date" value={form.transaction_date} onChange={(event) => updateField("transaction_date", event.target.value)} />
          <select className="select" value={form.wallet} onChange={(event) => updateField("wallet", event.target.value)}>
            <option value="">Карта</option>
            {wallets.map((wallet) => (
              <option key={wallet.id} value={wallet.id}>{wallet.name}</option>
            ))}
          </select>
          <input className="input wide" placeholder="Комментарий" value={form.comment} onChange={(event) => updateField("comment", event.target.value)} />
          {hasFamily && (
            <label className="checkbox-line">
              <input
                type="checkbox"
                checked={form.isFamily}
                onChange={(event) => setForm((current) => ({ ...current, isFamily: event.target.checked, category: "" }))}
              />
              <span>Это расход для семьи?</span>
            </label>
          )}
          <button className="primary-btn" onClick={submitForm}>{editingId ? "Обновить" : "Сохранить"}</button>
        </div>
        {(message || error) && <p className={`status-line ${error ? "error" : ""}`}>{message || error}</p>}

        <div className="table-card">
          <table>
            <thead>
              <tr>
                <th>Дата</th>
                <th>Категория</th>
                <th>Сумма</th>
                <th>Кошелёк</th>
                <th>Комментарий</th>
                <th>Для семьи?</th>
                <th>Действия</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((item) => (
                <tr key={item.id}>
                  <td>{formatDate(item.transaction_date)}</td>
                  <td>{item.category_name || "Категория"}</td>
                  <td className="negative">{formatCurrency(item.amount)}</td>
                  <td>{item.wallet_name || "-"}</td>
                  <td>{item.comment || "-"}</td>
                  <td>{item.space_type === "family" ? "Да" : "Нет"}</td>
                  <td className="action-cell">
                    <button className="table-btn" onClick={() => startEdit(item)}>Редактировать</button>
                    <button className="table-btn danger" onClick={() => setDeleteCandidate(item)}>Удалить</button>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan="7">Итого: {formatCurrency(total)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      {deleteCandidate && (
        <Modal title="Удалить расход?" onClose={() => setDeleteCandidate(null)}>
          <div className="form-stack">
            <p className="modal-text">
              Точно удалить расход на {formatCurrency(deleteCandidate.amount)}?
            </p>
            <div className="button-row">
              <button className="ghost-btn" onClick={() => setDeleteCandidate(null)}>Отмена</button>
              <button className="primary-btn" onClick={deleteItem}>Удалить</button>
            </div>
          </div>
        </Modal>
      )}

      {categoryModalOpen && (
        <Modal title={form.isFamily ? "Новая семейная категория" : "Новая категория"} onClose={() => setCategoryModalOpen(false)}>
          <div className="form-stack">
            <input
              className="input"
              placeholder="Название категории"
              value={newCategoryName}
              onChange={(event) => setNewCategoryName(event.target.value)}
            />
            <button className="primary-btn" onClick={createCategory}>Добавить</button>
          </div>
        </Modal>
      )}
    </div>
  );
}
