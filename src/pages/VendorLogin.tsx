import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Lock, Mail, Eye, EyeOff, Building2 } from 'lucide-react';
import api from '../services/api';

interface Props { onLogin: () => void; onBackToUser: () => void; onRegister: () => void; }

export default function VendorLogin({ onLogin, onBackToUser, onRegister }: Props) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setError('');
    if (!email.trim() || !password) return setError('Email and password are required');
    setLoading(true);
    try {
      await api.vendorMgmtLogin(email, password);
      onLogin();
    } catch (err: any) {
      const d = err.detail;
      setError(typeof d === 'string' ? d : Array.isArray(d) ? d.map((e: any) => e.msg || e.message || '').join('. ') : 'Login failed');
    }
    finally { setLoading(false); }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#111b21] items-center justify-center p-4 py-12">
      <div className="absolute top-0 w-full h-[220px] bg-[#2a3942] z-0" />
      <div className="z-10 w-full max-w-[420px]">
        <div className="flex items-center gap-3 mb-6">
          <Building2 className="w-8 h-8 text-white" />
          <span className="text-white text-lg font-medium">Vendor Portal</span>
        </div>
        <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="bg-[#202c33] rounded-lg p-8 shadow-xl">
          <div className="mb-6">
            <h2 className="text-xl text-[#e9edef] mb-2">Vendor Sign In</h2>
            <p className="text-[#8696a0] text-sm">Manage your bots and business</p>
          </div>
          {error && <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mb-4 p-3 bg-red-900/30 border border-red-800 text-red-400 text-sm rounded">{error}</motion.div>}
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="relative"><Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" /><input type="email" placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-3 focus:outline-none focus:border-[#00a884]" /></div>
            <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" /><input type={showPw ? 'text' : 'password'} placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-12 py-3 focus:outline-none focus:border-[#00a884]" /><button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8696a0]">{showPw ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}</button></div>
            <button type="submit" disabled={loading} className="w-full py-3 bg-[#00a884] hover:bg-[#06cf9c] disabled:opacity-50 text-white font-medium rounded-lg flex items-center justify-center gap-2 transition-colors">
              {loading ? <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <>Sign In <ArrowRight className="w-5 h-5" /></>}
            </button>
          </form>
          <div className="mt-6 space-y-2 text-center">
            <button onClick={onRegister} className="text-[#00a884] hover:underline text-sm block w-full">Don't have an account? Register your business</button>
            <button onClick={onBackToUser} className="text-[#8696a0] hover:text-[#e9edef] text-sm block w-full">← Back to User Login</button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
