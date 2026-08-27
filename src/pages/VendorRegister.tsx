import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, Building2, User, Lock, Mail, Phone, MapPin, Eye, EyeOff } from 'lucide-react';
import api from '../services/api';

interface Props { onSuccess: (vendorData?: any) => void; onBackToLogin: () => void; }

export default function VendorRegister({ onSuccess, onBackToLogin }: Props) {
  const [form, setForm] = useState({ business_name: '', owner_name: '', email: '', password: '', confirm_password: '', category: 'restaurant', phone: '', location: '' });
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const set = (k: string, v: string) => setForm(p => ({ ...p, [k]: v }));

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setError('');
    if (!form.business_name.trim()) return setError('Business name is required');
    if (!form.owner_name.trim()) return setError('Owner name is required');
    if (!form.email.trim()) return setError('Email is required');
    if (form.password.length < 8) return setError('Password must be at least 8 characters');
    if (form.password !== form.confirm_password) return setError('Passwords do not match');
    setLoading(true);
    try {
      const result = await api.vendorRegister(form);
      onSuccess(result.vendor || { business_name: form.business_name, owner_name: form.owner_name, category: form.category });
    } catch (err: any) {
      if (err.detail) {
        if (typeof err.detail === 'string') {
          setError(err.detail);
        } else if (Array.isArray(err.detail)) {
          // Pydantic validation errors come as array
          const msg = err.detail.map((e: any) => e.msg || e.message || JSON.stringify(e)).join('. ');
          setError(msg);
        } else {
          setError('Registration failed. Please check your details.');
        }
      } else {
        setError('Registration failed. Please try again.');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#111b21] items-center justify-center p-4 py-12">
      <div className="absolute top-0 w-full h-[220px] bg-[#2a3942] z-0" />
      <div className="z-10 w-full max-w-[460px]">
        <div className="flex items-center gap-3 mb-6"><Building2 className="w-8 h-8 text-white" /><span className="text-white text-lg font-medium">Vendor Registration</span></div>
        <motion.div initial={{ y: 20, opacity: 0 }} animate={{ y: 0, opacity: 1 }} className="bg-[#202c33] rounded-lg p-6 shadow-xl">
          <h2 className="text-xl text-[#e9edef] mb-1">Create Vendor Account</h2>
          <p className="text-[#8696a0] text-sm mb-4">Register your business to create AI bots</p>

          {error && <div className="mb-3 p-3 bg-red-900/30 border border-red-800 text-red-400 text-sm rounded">{error}</div>}

          <form onSubmit={handleSubmit} className="space-y-3">
            <div className="relative"><Building2 className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input placeholder="Business Name" value={form.business_name} onChange={e => set('business_name', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>
            <div className="relative"><User className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input placeholder="Owner Name" value={form.owner_name} onChange={e => set('owner_name', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>
            <div className="relative"><Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input type="email" placeholder="Email" value={form.email} onChange={e => set('email', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>

            <select value={form.category} onChange={e => set('category', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]">
              <option value="gym">🏋️ Gym</option>
              <option value="restaurant">🍽️ Restaurant</option>
              <option value="grocery">🛒 Grocery</option>
            </select>

            <div className="grid grid-cols-2 gap-3">
              <div className="relative"><Phone className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input placeholder="Phone" value={form.phone} onChange={e => set('phone', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>
              <div className="relative"><MapPin className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input placeholder="Location" value={form.location} onChange={e => set('location', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>
            </div>

            <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input type={showPw ? 'text' : 'password'} placeholder="Password" value={form.password} onChange={e => set('password', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-10 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /><button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8696a0]">{showPw ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}</button></div>
            <div className="relative"><Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" /><input type={showPw ? 'text' : 'password'} placeholder="Confirm Password" value={form.confirm_password} onChange={e => set('confirm_password', e.target.value)} className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" /></div>

            <button type="submit" disabled={loading} className="w-full py-2.5 bg-[#00a884] hover:bg-[#06cf9c] disabled:opacity-50 text-white font-medium rounded-lg flex items-center justify-center gap-2 transition-colors">
              {loading ? <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <>Create Account <ArrowRight className="w-4 h-4" /></>}
            </button>
          </form>
          <div className="mt-4 text-center"><button onClick={onBackToLogin} className="text-[#00a884] hover:underline text-sm">Already have an account? Sign in</button></div>
        </motion.div>
      </div>
    </div>
  );
}
