import { useState } from "react";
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
};

export default function Income() {
  const { data, loading, error, refresh } = useAppData();
  const [editingId, setEditingId] = useState(null);
  const [message, setMessage] = useState("");
  const [form, setForm] = useState(defaultForm);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [categoryModalOpen, setCategoryModalOpen] = useState(false);
  const [deleteCandidate, setDeleteCandidate] = useState(null);
  const income = data?.transactions?.income || [];
  const categories = data?.categories?.personal_income || [];
  const wallets = data?.wallets?.filter((wallet) => wallet.wallet_type !== "cash") || [];
  const total = income.reduce((sum, item) => sum + Number(item.amount), 0);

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
    if (!form.wallet) {
      setMessage("Выберите счет или карту для зачисления.");
      return;
    }
    const payload = {
      amount: form.amount,
      category: Number(form.category),
      transaction_date: form.transaction_date,
      wallet: form.wallet ? Number(form.wallet) : null,
      comment: form.comment,
      space_type: "personal",
      transaction_type: "income",
    };
    try {
      if (editingId) {
        await api.updateTransaction(editingId, payload);
        setMessage("Доход обновлён.");
      } else {
        await api.createTransaction(payload);
        setMessage("Доход добавлен.");
      }
      setEditingId(null);
      setForm({ ...defaultForm, wallet: wallets[0] ? String(wallets[0].id) : "" });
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
        category_type: "income",
        space_type: "personal",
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
      setMessage("Доход удалён.");
      setDeleteCandidate(null);
      await refresh();
    } catch (err) {
      setMessage(err.message);
    }
  }

  if (loading) return <div className="panel">Загрузка доходов...</div>;

  return (
    <div className="page-grid">
      <section className="panel">
        <div className="section-head spread">
          <div>
            <div className="eyebrow">Доходы</div>
            <h1>Мои доходы</h1>
          </div>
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
            <option value="">Куда зачислено</option>
            {wallets.map((wallet) => (
              <option key={wallet.id} value={wallet.id}>{wallet.name}</option>
            ))}
          </select>
          <input className="input wide" placeholder="Комментарий" value={form.comment} onChange={(event) => updateField("comment", event.target.value)} />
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
                <th>Куда зачислено</th>
                <th>Комментарий</th>
                <th>Действия</th>
              </tr>
            </thead>
            <tbody>
              {income.map((item) => (
                <tr key={item.id}>
                  <td>{formatDate(item.transaction_date)}</td>
                  <td>{item.category_name || "Категория"}</td>
                  <td>{formatCurrency(item.amount)}</td>
                  <td>{item.wallet_name || "-"}</td>
                  <td>{item.comment || "-"}</td>
                  <td className="action-cell">
                    <button className="table-btn" onClick={() => startEdit(item)}>Редактировать</button>
                    <button className="table-btn danger" onClick={() => setDeleteCandidate(item)}>Удалить</button>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan="6">Всего доходов за период: {formatCurrency(total)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      </section>

      {deleteCandidate && (
        <Modal title="Удалить доход?" onClose={() => setDeleteCandidate(null)}>
          <div className="form-stack">
            <p className="modal-text">Точно удалить доход на {formatCurrency(deleteCandidate.amount)}?</p>
            <div className="button-row">
              <button className="ghost-btn" onClick={() => setDeleteCandidate(null)}>Отмена</button>
              <button className="primary-btn" onClick={deleteItem}>Удалить</button>
            </div>
          </div>
        </Modal>
      )}

      {categoryModalOpen && (
        <Modal title="Новая категория дохода" onClose={() => setCategoryModalOpen(false)}>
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
