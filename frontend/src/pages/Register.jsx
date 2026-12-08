import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function Register() {
  const navigate = useNavigate();
  const { register } = useAuth();
  const [form, setForm] = useState({
    first_name: "",
    email: "",
    password: "",
    confirm_password: "",
  });
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.first_name.trim()) {
      setError("Введите имя.");
      return;
    }
    if (form.first_name.trim().length < 2) {
      setError("Имя должно содержать минимум 2 символа.");
      return;
    }
    if (form.password.length < 8) {
      setError("Пароль слишком короткий: минимум 8 символов.");
      return;
    }
    if (!/^[\x21-\x7E]+$/.test(form.password)) {
      setError("Пароль должен быть на английском: используйте латинские буквы, цифры и символы без пробелов.");
      return;
    }
    if (form.password !== form.confirm_password) {
      setError("Пароли не совпадают.");
      return;
    }
    try {
      await register(form);
      localStorage.setItem("finfamily_needs_card_balance", "1");
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Не получилось зарегистрироваться. Проверьте данные.");
    }
  }

  return (
    <section className="auth-card">
      <h1>Регистрация в FinFamily</h1>
      <form className="auth-form" onSubmit={handleSubmit}>
        <input
          className="input"
          required
          placeholder="Имя"
          value={form.first_name}
          onChange={(event) => setForm((current) => ({ ...current, first_name: event.target.value }))}
        />
        <input
          className="input"
          type="email"
          required
          placeholder="Email"
          value={form.email}
          onChange={(event) => setForm((current) => ({ ...current, email: event.target.value }))}
        />
        <input
          className="input"
          type="password"
          required
          placeholder="Пароль"
          value={form.password}
          onChange={(event) => setForm((current) => ({ ...current, password: event.target.value }))}
        />
        <input
          className="input"
          type="password"
          required
          placeholder="Подтверждение пароля"
          value={form.confirm_password}
          onChange={(event) => setForm((current) => ({ ...current, confirm_password: event.target.value }))}
        />
        {error && <p className="status-line error">{error}</p>}
        <button className="primary-btn auth-submit" type="submit">Зарегистрироваться</button>
      </form>
      <p className="auth-switch">Уже есть аккаунт? <Link to="/login">Войти</Link></p>
    </section>
  );
}
