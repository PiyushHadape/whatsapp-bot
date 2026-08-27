import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { X } from 'lucide-react';

export interface ToastItem {
  id: number;
  title?: string;
  message: string;
  emoji?: string;
  type?: 'info' | 'success' | 'warning';
}

let toastIdCounter = 0;
let globalAddToast: ((toast: Omit<ToastItem, 'id'>) => void) | null = null;

export function showToast(message: string, emoji?: string, type?: 'info' | 'success' | 'warning', title?: string) {
  if (globalAddToast) {
    globalAddToast({ message, emoji, type, title });
  }
}

export default function ToastContainer() {
  const [toasts, setToasts] = useState<ToastItem[]>([]);

  useEffect(() => {
    globalAddToast = (toast) => {
      const id = ++toastIdCounter;
      setToasts(prev => {
        // Max 4 toasts at a time
        const next = prev.length >= 4 ? prev.slice(1) : prev;
        return [...next, { ...toast, id }];
      });
      setTimeout(() => {
        setToasts(prev => prev.filter(t => t.id !== id));
      }, 4000);
    };
    return () => { globalAddToast = null; };
  }, []);

  const dismiss = (id: number) => setToasts(prev => prev.filter(t => t.id !== id));

  return (
    <div className="fixed top-4 right-4 z-[200] flex flex-col gap-2 pointer-events-none" style={{ maxWidth: '380px', width: '100%' }}>
      <AnimatePresence>
        {toasts.map(toast => (
          <motion.div
            key={toast.id}
            initial={{ opacity: 0, y: -20, x: 40, scale: 0.9 }}
            animate={{ opacity: 1, y: 0, x: 0, scale: 1 }}
            exit={{ opacity: 0, x: 80, scale: 0.9 }}
            transition={{ type: 'spring', stiffness: 500, damping: 35 }}
            className="pointer-events-auto cursor-pointer"
            onClick={() => dismiss(toast.id)}
          >
            <div className="bg-[#1f2c34] rounded-2xl shadow-[0_8px_32px_rgba(0,0,0,0.5)] border border-[#2a3942] overflow-hidden">
              {/* Accent bar */}
              <div className={`h-[3px] ${
                toast.type === 'success' ? 'bg-[#25D366]' :
                toast.type === 'warning' ? 'bg-[#f59e0b]' :
                'bg-[#00a884]'
              }`} />

              <div className="flex items-start gap-3 px-4 py-3">
                {/* Emoji avatar */}
                {toast.emoji && (
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center flex-shrink-0 text-lg ${
                    toast.type === 'success' ? 'bg-[#25D366]/20' :
                    toast.type === 'warning' ? 'bg-[#f59e0b]/20' :
                    'bg-[#00a884]/20'
                  }`}>
                    {toast.emoji}
                  </div>
                )}

                {/* Content */}
                <div className="flex-1 min-w-0">
                  {toast.title && (
                    <p className="text-[#e9edef] text-sm font-semibold mb-0.5 truncate">{toast.title}</p>
                  )}
                  <p className="text-[#d1d7db] text-sm leading-snug line-clamp-2">{toast.message}</p>
                  <p className="text-[#667781] text-[10px] mt-1">just now</p>
                </div>

                {/* Close */}
                <button
                  onClick={(e) => { e.stopPropagation(); dismiss(toast.id); }}
                  className="text-[#667781] hover:text-[#d1d7db] transition-colors flex-shrink-0 mt-0.5"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>
          </motion.div>
        ))}
      </AnimatePresence>
    </div>
  );
}
