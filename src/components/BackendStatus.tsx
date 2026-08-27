import { motion } from 'framer-motion';
import { useAuth } from '../context/AuthContext';
import { Wifi, WifiOff } from 'lucide-react';

export default function BackendStatus() {
  const { isBackendLive } = useAuth();

  return (
    <div className="fixed bottom-4 left-4 z-[100] flex items-center gap-2 px-3 py-1.5 rounded-full bg-[#202c33]/80 backdrop-blur-md border border-[#3b4a54] shadow-lg">
      <motion.div
        animate={{ 
          scale: isBackendLive ? [1, 1.2, 1] : 1,
          opacity: isBackendLive ? 1 : 0.5
        }}
        transition={{ repeat: Infinity, duration: 2 }}
        className={`w-2 h-2 rounded-full ${isBackendLive ? 'bg-[#25D366]' : 'bg-red-500'}`}
      />
      <span className="text-[10px] font-medium uppercase tracking-wider text-[#d1d7db]">
        API: {isBackendLive ? 'Live' : 'Off'}
      </span>
      {isBackendLive ? (
        <Wifi className="w-3 h-3 text-[#25D366]" />
      ) : (
        <WifiOff className="w-3 h-3 text-red-500" />
      )}
    </div>
  );
}
