import { createContext, useCallback, useContext, useMemo, useState, useRef } from 'react';
import { CheckCircle2, AlertTriangle, Info, X } from 'lucide-react';

const ToastContext = createContext(null);

export function ToastProvider({ children }) {
  const [items, setItems] = useState([]);
  const idRef = useRef(0);

  const dismiss = useCallback((id) => {
    setItems((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const toast = useCallback((message, type = 'info', duration = 3500) => {
    idRef.current += 1;
    const id = idRef.current;
    setItems((prev) => [...prev.slice(-3), { id, message, type }]);
    if (duration > 0) setTimeout(() => dismiss(id), duration);
    return id;
  }, [dismiss]);

  const value = useMemo(() => ({ toast }), [toast]);

  const icons = {
    success: <CheckCircle2 size={18} aria-hidden="true" />,
    error: <AlertTriangle size={18} aria-hidden="true" />,
    info: <Info size={18} aria-hidden="true" />,
  };

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="toast-stack" aria-live="polite" aria-atomic="false">
        {items.map((t) => (
          <div key={t.id} className={`toast toast-${t.type}`} role="status">
            <span className="toast-icon">{icons[t.type] || icons.info}</span>
            <span className="toast-text">{t.message}</span>
            <button type="button" className="icon-btn toast-close" onClick={() => dismiss(t.id)} aria-label="Close">
              <X size={16} aria-hidden="true" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error('useToast must be used inside ToastProvider');
  return ctx;
}
