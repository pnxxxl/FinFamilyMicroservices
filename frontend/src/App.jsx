import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { useEffect, useState } from "react";
import { api } from "./api/client";
import Header from "./components/Layout/Header";
import Modal from "./components/Modal";
import { useAppData } from "./contexts/AppDataContext";
import { useAuth } from "./contexts/AuthContext";
import Dashboard from "./pages/Dashboard";
import Expenses from "./pages/Expenses";
import Family from "./pages/Family";
import GoalsAndAccounts from "./pages/GoalsAndAccounts";
import Income from "./pages/Income";
import Login from "./pages/Login";
import Profile from "./pages/Profile";
import Register from "./pages/Register";
import Reports from "./pages/Reports";
import PlannedPayments from "./pages/PlannedPayments";

function ProtectedRoute({ children }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

function PublicRoute({ children }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? <Navigate to="/" replace /> : children;
}

export default function App() {
  const location = useLocation();
  const { isAuthenticated } = useAuth();
  const { refresh } = useAppData();
  const [showInitialBalance, setShowInitialBalance] = useState(false);
  const [cardBalance, setCardBalance] = useState("");
  const [balanceError, setBalanceError] = useState("");
  const isAuthPage = location.pathname === "/login" || location.pathname === "/register";

  useEffect(() => {
    setShowInitialBalance(isAuthenticated && localStorage.getItem("finfamily_needs_card_balance") === "1");
  }, [isAuthenticated]);

  async function saveInitialBalance() {
    if (cardBalance === "" || Number(cardBalance) < 0) {
      setBalanceError("Введите баланс карты: число не меньше нуля.");
      return;
    }
    try {
      await api.setCardBalance(cardBalance);
      localStorage.removeItem("finfamily_needs_card_balance");
      setShowInitialBalance(false);
      setCardBalance("");
      setBalanceError("");
      await refresh();
    } catch (err) {
      setBalanceError(err.message);
    }
  }

  return (
    <div className="app-shell">
      {!isAuthPage && <Header />}
      <main className={isAuthPage ? "auth-shell" : "page-shell"}>
        <Routes>
          <Route path="/login" element={<PublicRoute><Login /></PublicRoute>} />
          <Route path="/register" element={<PublicRoute><Register /></PublicRoute>} />
          <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/expenses" element={<ProtectedRoute><Expenses /></ProtectedRoute>} />
          <Route path="/income" element={<ProtectedRoute><Income /></ProtectedRoute>} />
          <Route path="/goals-and-accounts" element={<ProtectedRoute><GoalsAndAccounts /></ProtectedRoute>} />
          <Route path="/reports" element={<ProtectedRoute><Reports /></ProtectedRoute>} />
          <Route path="/planned-payments" element={<ProtectedRoute><PlannedPayments /></ProtectedRoute>} />
          <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
          <Route path="/family" element={<ProtectedRoute><Family /></ProtectedRoute>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
      {showInitialBalance && !isAuthPage && (
        <Modal title="Баланс карты" onClose={() => {}} disableClose>
          <div className="form-stack">
            <p className="modal-text">Введите текущий баланс на карте. После этого он появится в личном кабинете.</p>
            <input
              className="input"
              type="number"
              min="0"
              step="0.01"
              autoFocus
              placeholder="Баланс на карте"
              value={cardBalance}
              onChange={(event) => setCardBalance(event.target.value)}
            />
            {balanceError && <p className="status-line error">{balanceError}</p>}
            <button className="primary-btn" onClick={saveInitialBalance}>Сохранить</button>
          </div>
        </Modal>
      )}
    </div>
  );
}
