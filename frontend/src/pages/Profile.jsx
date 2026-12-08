import { Camera } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import Modal from "../components/Modal";
import { useAppData } from "../contexts/AppDataContext";
import { useAuth } from "../contexts/AuthContext";
import { formatCurrency } from "../utils/format";

export default function Profile() {
  const navigate = useNavigate();
  const { logout } = useAuth();
  const { data, loading, error, refresh } = useAppData();
  const profile = data?.profile;
  const user = profile?.user;
  const family = profile?.family;
  const cardWallet = data?.wallets?.find((wallet) => wallet.wallet_type === "card");
  const [message, setMessage] = useState("");
  const [modal, setModal] = useState(null);
  const [familyForm, setFamilyForm] = useState({ name: "", invite_code: "" });
  const [profileForm, setProfileForm] = useState({ first_name: "", photo: null });
  const [passwordForm, setPasswordForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const photoInputRef = useRef(null);

  useEffect(() => {
    setProfileForm({ first_name: user?.first_name || "", photo: null });
  }, [user?.first_name, user?.photo_url]);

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

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  async function saveProfile() {
    await saveProfileWithPhoto(profileForm.photo);
  }

  async function saveProfileWithPhoto(photo) {
    const formData = new FormData();
    formData.append("first_name", profileForm.first_name);
    if (photo) {
      formData.append("photo", photo);
    }
    await run(() => api.updateProfile(formData), "Профиль обновлён.");
  }

  function changePassword() {
    if (passwordForm.new_password.length < 8) {
      setMessage("Пароль слишком короткий: минимум 8 символов.");
      return;
    }
    if (!/^[\x21-\x7E]+$/.test(passwordForm.new_password)) {
      setMessage("Пароль должен быть на английском: используйте латинские буквы, цифры и символы без пробелов.");
      return;
    }
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setMessage("Пароли не совпадают.");
      return;
    }
    run(() => api.changePassword(passwordForm), "Пароль изменён.");
  }

  if (loading) return <div className="panel">Загрузка профиля...</div>;

  return (
    <div className="page-grid">
      <section className="content-grid two-columns">
        <div className="panel">
          <div className="section-head"><h1>Профиль</h1></div>
          <div className="profile-card">
            <button className="avatar-upload" type="button" onClick={() => photoInputRef.current?.click()} title="Сменить фото">
              <img src={user?.photo_url || "/default-avatar.svg"} alt={user?.first_name || "Профиль"} className="avatar-large" />
              <span><Camera size={18} /> Сменить</span>
            </button>
            <input
              ref={photoInputRef}
              className="visually-hidden"
              type="file"
              accept="image/jpeg,image/png,image/jpg"
              onChange={(event) => {
                const photo = event.target.files?.[0] || null;
                setProfileForm((current) => ({ ...current, photo }));
                if (photo) {
                  saveProfileWithPhoto(photo);
                }
              }}
            />
            <div className="profile-fields">
              <label>Имя<input className="input" value={profileForm.first_name} onChange={(event) => setProfileForm((current) => ({ ...current, first_name: event.target.value }))} /></label>
              <label>Email<input className="input" value={user?.email || ""} disabled /></label>
              <label>Баланс на карте<input className="input" value={formatCurrency(cardWallet?.balance || 0)} disabled /></label>
              <div className="button-row">
                <button className="primary-btn" onClick={saveProfile}>Сохранить изменения</button>
                <button className="ghost-btn" onClick={handleLogout}>Выйти</button>
              </div>
            </div>
          </div>
        </div>
        <div className="panel">
          <div className="section-head"><h2>Безопасность</h2></div>
          <div className="form-stack">
            <input className="input" type="password" placeholder="Старый пароль" value={passwordForm.current_password} onChange={(event) => setPasswordForm((current) => ({ ...current, current_password: event.target.value }))} />
            <input className="input" type="password" placeholder="Новый пароль" value={passwordForm.new_password} onChange={(event) => setPasswordForm((current) => ({ ...current, new_password: event.target.value }))} />
            <input className="input" type="password" placeholder="Подтверждение" value={passwordForm.confirm_password} onChange={(event) => setPasswordForm((current) => ({ ...current, confirm_password: event.target.value }))} />
            <button className="secondary-btn" onClick={changePassword}>Сменить пароль</button>
          </div>
        </div>
      </section>

      {(message || error) && <p className={`status-line ${error ? "error" : ""}`}>{message || error}</p>}

      <section className="panel">
        <div className="section-head"><h2>Семья</h2></div>
        {!family ? (
          <div className="empty-state slim">
            <p>Вы пока не состоите в семье</p>
            <div className="button-row">
              <button className="primary-btn" onClick={() => setModal("createFamily")}>Создать семью</button>
              <button className="secondary-btn" onClick={() => setModal("joinFamily")}>Вступить по коду</button>
            </div>
          </div>
        ) : (
          <div className="family-summary">
            <div className="family-meta">
              <strong>{family.name}</strong>
              <span>Ваша роль: {profile.role === "admin" ? "Администратор" : "Участник"}</span>
              <span>Код приглашения: {family.invite_code}</span>
              <button className="ghost-btn" onClick={() => run(() => api.leaveFamily(), "Вы вышли из семьи.")}>Выйти из семьи</button>
            </div>
            <div className="member-list">
              {family.memberships.map((membership) => (
                <div key={membership.id} className="member-card">
                  <img src={membership.user.photo_url || membership.user.photo || "/default-avatar.svg"} alt={membership.user.first_name} />
                  <div>
                    <strong>{membership.user.first_name}</strong>
                    <span>{membership.role_display}</span>
                  </div>
                  {profile.role === "admin" && membership.user.id !== user.id && <button className="ghost-btn" onClick={() => run(() => api.removeMember(membership.id), "Участник удалён.")}>Удалить</button>}
                </div>
              ))}
            </div>
          </div>
        )}
      </section>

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
