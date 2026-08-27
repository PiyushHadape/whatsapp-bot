import { motion } from 'framer-motion';
import { Store } from 'lucide-react';

const EMOJI: Record<string, string> = { gym: '🏋️', restaurant: '🍽️', grocery: '🛒' };

interface Props {
  vendorName: string;
  ownerName: string;
  category: string;
}

export default function VendorWelcome({ vendorName, ownerName, category }: Props) {
  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0, transition: { duration: 0.5 } }}
      className="fixed inset-0 z-[300] bg-[#111b21] flex flex-col items-center justify-center"
    >
      {/* Animated icon */}
      <motion.div
        initial={{ scale: 0, rotate: -180 }}
        animate={{ scale: 1, rotate: 0 }}
        transition={{ type: 'spring', stiffness: 200, damping: 15, delay: 0.2 }}
        className="w-24 h-24 bg-[#00a884] rounded-3xl flex items-center justify-center mb-8 shadow-lg shadow-[#00a884]/30"
      >
        <span className="text-5xl">{EMOJI[category] || '🏢'}</span>
      </motion.div>

      {/* Welcome text */}
      <motion.p
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="text-[#8696a0] text-sm uppercase tracking-[3px] mb-3"
      >
        Welcome
      </motion.p>

      <motion.h1
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.7 }}
        className="text-3xl font-bold text-[#e9edef] mb-2 text-center px-4"
      >
        {ownerName || 'Vendor'}
      </motion.h1>

      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.9 }}
        className="flex items-center gap-2 text-[#00a884]"
      >
        <Store className="w-5 h-5" />
        <span className="text-lg font-medium">{vendorName}</span>
      </motion.div>

      <motion.p
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 1.3 }}
        className="text-[#667781] text-xs mt-6 uppercase tracking-widest"
      >
        Setting up your dashboard...
      </motion.p>

      {/* Loading bar */}
      <motion.div className="w-48 h-1 bg-[#2a3942] rounded-full overflow-hidden mt-4">
        <motion.div
          className="h-full bg-[#00a884]"
          initial={{ width: '0%' }}
          animate={{ width: '100%' }}
          transition={{ duration: 3, ease: 'easeInOut' }}
        />
      </motion.div>
    </motion.div>
  );
}
