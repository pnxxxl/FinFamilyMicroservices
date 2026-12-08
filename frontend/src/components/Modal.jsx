import { X } from "lucide-react";

export default function Modal({ title, children, onClose, disableClose = false }) {
  const close = disableClose ? undefined : onClose;

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={close}>
      <section className="modal-panel" role="dialog" aria-modal="true" onMouseDown={(event) => event.stopPropagation()}>
        <div className="modal-head">
          <h2>{title}</h2>
          {!disableClose && (
            <button className="icon-btn" onClick={onClose} aria-label="Закрыть">
              <X size={18} />
            </button>
          )}
        </div>
        {children}
      </section>
    </div>
  );
}
