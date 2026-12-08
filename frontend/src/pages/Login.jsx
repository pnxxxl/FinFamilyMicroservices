import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../contexts/AuthContext";

export default function Login() {
  const navigate = useNavigate();
  const { login } = useAuth();
  const [form, setForm] = useState({ email: "", password: "", remember_me: true });
  const [error, setError] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    if (!form.email || !form.password) {
      setError("Заполните все поля");
      return;
    }
    try {
      await login(form);
      navigate("/", { replace: true });
    } catch {
      setError("Неверный email или пароль");
    }
  }

  return (
    <section className="auth-card">
      <h1>Вход в FinFamily</h1>
      <form className="auth-form" onSubmit={handleSubmit}>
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
        <label className="checkbox-line">
          <input
            type="checkbox"
            checked={form.remember_me}
            onChange={(event) => setForm((current) => ({ ...current, remember_me: event.target.checked }))}
          />
          <span>Запомнить меня</span>
        </label>
        {error && <p className="status-line error">{error}</p>}
        <button className="primary-btn auth-submit" type="submit">Войти</button>
      </form>
      <p className="auth-switch">Нет аккаунта? <Link to="/register">Зарегистрироваться</Link></p>
    </section>
  );
}
