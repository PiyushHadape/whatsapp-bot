import { motion, AnimatePresence } from 'framer-motion';

interface Props {
  open: boolean;
  title: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  onConfirm: () => void;
  onCancel: () => void;
  danger?: boolean;
}

export default function ConfirmDialog({ open, title, message, confirmLabel = 'Confirm', cancelLabel = 'Cancel', onConfirm, onCancel, danger }: Props) {
  return (
    <AnimatePresence>
      {open && (
        <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
          className="fixed inset-0 z-[300] bg-black/60 flex items-center justify-center p-4">
          <motion.div initial={{ scale: 0.9, y: 20 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.9, y: 20 }}
            className="bg-[#202c33] rounded-xl w-full max-w-sm shadow-2xl border border-[#2a3942] p-6 text-center">
            <h3 className="text-lg font-semibold text-[#e9edef] mb-2">{title}</h3>
            <p className="text-sm text-[#8696a0] mb-6">{message}</p>
            <div className="flex gap-3">
              <button onClick={onCancel}
                className="flex-1 py-2.5 text-sm text-[#d1d7db] border border-[#3b4a54] rounded-lg hover:bg-[#2a3942] transition-colors">
                {cancelLabel}
              </button>
              <button onClick={onConfirm}
                className={`flex-1 py-2.5 text-sm font-medium rounded-lg transition-colors ${
                  danger ? 'bg-red-600 hover:bg-red-700 text-white' : 'bg-[#00a884] hover:bg-[#06cf9c] text-white'
                }`}>
                {confirmLabel}
              </button>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
