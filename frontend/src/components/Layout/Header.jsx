import { NavLink, useNavigate } from "react-router-dom";
import { LogOut } from "lucide-react";
import { useAppData } from "../../contexts/AppDataContext";
import { useAuth } from "../../contexts/AuthContext";

const items = [
  ["/", "Главная"],
  ["/expenses", "Расходы"],
  ["/income", "Доходы"],
  ["/goals-and-accounts", "Счета и цели"],
  ["/planned-payments", "Плановые платежи"],
  ["/reports", "Отчёты"],
  ["/profile", "Профиль"],
  ["/family", "Семья"],
];

export default function Header() {
  const navigate = useNavigate();
  const { data } = useAppData();
  const { logout } = useAuth();
  const user = data?.profile?.user;

  return (
    <header className="topbar">
      <div className="brand-block">
        <div className="brand-mark">FF</div>
        <div>
          <div className="brand-title">FinFamily</div>
          <div className="brand-subtitle">Личные и семейные финансы</div>
        </div>
      </div>
      <nav className="topnav">
        {items.map(([to, label]) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) => (isActive ? "nav-link active" : "nav-link")}
          >
            {label}
          </NavLink>
        ))}
      </nav>
      <button className="user-pill" type="button" onClick={() => navigate("/profile")}>
        <img src={user?.photo_url || user?.photo || "/default-avatar.svg"} alt={user?.first_name || "Профиль"} />
        <div>
          <strong>{user?.first_name || "Пользователь"}</strong>
          <span>{data?.profile?.family?.name || "Личное пространство"}</span>
        </div>
        <span className="icon-btn" onClick={(event) => { event.stopPropagation(); logout(); }} title="Выйти" role="button" tabIndex={0}>
          <LogOut size={18} />
        </span>
      </button>
    </header>
  );
}
