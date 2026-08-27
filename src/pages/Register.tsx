import { useState } from 'react';
import { motion } from 'framer-motion';
import { ArrowRight, User, Lock, Mail, Eye, EyeOff, Check, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

interface RegisterProps {
  onSwitchToLogin: () => void;
  onSuccess: () => void;
}

export default function Register({ onSwitchToLogin, onSuccess }: RegisterProps) {
  const { register, isBackendLive } = useAuth();
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  // Password requirements
  const hasMinLength = password.length >= 8;
  const hasUppercase = /[A-Z]/.test(password);
  const hasLowercase = /[a-z]/.test(password);
  const hasNumber = /[0-9]/.test(password);
  const passwordsMatch = password === confirmPassword && confirmPassword.length > 0;

  const validateForm = () => {
    if (!username.trim()) return 'Username is required';
    if (username.length < 3) return 'Username must be at least 3 characters';
    if (!/^[a-zA-Z0-9_]+$/.test(username)) return 'Username can only contain letters, numbers, and underscores';
    
    if (!email.trim()) return 'Email is required';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return 'Invalid email address';
    
    if (!hasMinLength) return 'Password must be at least 8 characters';
    if (!hasUppercase) return 'Password must contain at least 1 uppercase letter';
    if (!hasLowercase) return 'Password must contain at least 1 lowercase letter';
    if (!hasNumber) return 'Password must contain at least 1 number';
    
    if (!passwordsMatch) return 'Passwords do not match';
    
    return null;
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    
    const validationError = validateForm();
    if (validationError) {
      setError(validationError);
      return;
    }

    setIsLoading(true);
    
    try {
      await register({
        username,
        email,
        password,
        confirm_password: confirmPassword,
      });
      onSuccess();
    } catch (err: any) {
      if (err.detail) {
        if (typeof err.detail === 'string') {
          setError(err.detail);
        } else if (Array.isArray(err.detail)) {
          setError(err.detail[0]?.message || err.detail[0]?.msg || 'Registration failed');
        }
      } else {
        setError('Registration failed. Please try again.');
      }
    } finally {
      setIsLoading(false);
    }
  };

  const RequirementItem = ({ met, text }: { met: boolean; text: string }) => (
    <div className={`flex items-center gap-2 text-xs ${met ? 'text-[#25D366]' : 'text-[#8696a0]'}`}>
      {met ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
      {text}
    </div>
  );

  return (
    <div className="min-h-screen flex flex-col bg-[#111b21] items-center justify-center p-4 py-12">
      <div className="absolute top-0 w-full h-[220px] bg-[#00a884] z-0" />
      
      <div className="z-10 w-full max-w-[420px]">
        <div className="flex items-center gap-3 mb-6">
          <svg viewBox="0 0 24 24" className="w-10 h-10 text-white" fill="currentColor">
            <path d="M17.472 14.382c-.297-.149-1.758-.867-2.03-.967-.273-.099-.471-.148-.67.15-.197.297-.767.966-.94 1.164-.173.199-.347.223-.644.075-.297-.15-1.255-.463-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.298-.347.446-.52.149-.174.198-.298.298-.497.099-.198.05-.371-.025-.52-.075-.149-.669-1.612-.916-2.207-.242-.579-.487-.5-.669-.51-.173-.008-.371-.01-.57-.01-.198 0-.52.074-.792.372-.272.297-1.04 1.016-1.04 2.479 0 1.462 1.065 2.875 1.213 3.074.149.198 2.096 3.2 5.077 4.487.709.306 1.262.489 1.694.625.712.227 1.36.195 1.871.118.571-.085 1.758-.719 2.006-1.413.248-.694.248-1.289.173-1.413-.074-.124-.272-.198-.57-.347m-5.421 7.403h-.004a9.87 9.87 0 01-5.031-1.378l-.361-.214-3.741.982.998-3.648-.235-.374a9.86 9.86 0 01-1.51-5.26c.001-5.45 4.436-9.884 9.888-9.884 2.64 0 5.122 1.03 6.988 2.898a9.825 9.825 0 012.893 6.994c-.003 5.45-4.437 9.884-9.885 9.884m8.413-18.297A11.815 11.815 0 0012.05 0C5.495 0 .16 5.335.157 11.892c0 2.096.547 4.142 1.588 5.945L.057 24l6.305-1.654a11.882 11.882 0 005.683 1.448h.005c6.554 0 11.89-5.335 11.893-11.893a11.821 11.821 0 00-3.48-8.413z"/>
          </svg>
          <span className="text-white text-lg font-medium">WhatsApp</span>
        </div>

        <motion.div 
          initial={{ y: 20, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          className="bg-[#202c33] rounded-lg p-8 shadow-xl"
        >
          <div className="mb-6">
            <h2 className="text-xl font-normal text-[#e9edef] mb-2">Create Account</h2>
            <p className="text-[#8696a0] text-sm">Register to start chatting with AI assistants</p>
          </div>

          {!isBackendLive && (
            <motion.div 
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-4 p-3 bg-yellow-900/30 border border-yellow-800 text-yellow-400 text-sm rounded flex items-center gap-2"
            >
              <span className="w-2 h-2 bg-yellow-500 rounded-full animate-pulse" />
              Backend server is offline. Please start the server first.
            </motion.div>
          )}

          {error && (
            <motion.div 
              initial={{ opacity: 0, y: -10 }}
              animate={{ opacity: 1, y: 0 }}
              className="mb-4 p-3 bg-red-900/30 border border-red-800 text-red-400 text-sm rounded"
            >
              {error}
            </motion.div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="relative">
              <User className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" />
              <input 
                type="text" 
                placeholder="Username"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-3 focus:outline-none focus:border-[#00a884] transition-colors"
              />
            </div>

            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" />
              <input 
                type="email" 
                placeholder="Email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-3 focus:outline-none focus:border-[#00a884] transition-colors"
              />
            </div>

            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" />
              <input 
                type={showPassword ? 'text' : 'password'}
                placeholder="Password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-12 py-3 focus:outline-none focus:border-[#00a884] transition-colors"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8696a0] hover:text-[#d1d7db] transition-colors"
              >
                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
              </button>
            </div>

            {password.length > 0 && (
              <div className="space-y-1 px-1">
                <RequirementItem met={hasMinLength} text="At least 8 characters" />
                <RequirementItem met={hasUppercase} text="At least 1 uppercase letter" />
                <RequirementItem met={hasLowercase} text="At least 1 lowercase letter" />
                <RequirementItem met={hasNumber} text="At least 1 number" />
              </div>
            )}

            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-[#8696a0]" />
              <input 
                type={showPassword ? 'text' : 'password'}
                placeholder="Confirm Password"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg pl-10 pr-4 py-3 focus:outline-none focus:border-[#00a884] transition-colors"
              />
            </div>

            {confirmPassword.length > 0 && (
              <div className="px-1">
                <RequirementItem met={passwordsMatch} text="Passwords match" />
              </div>
            )}

            <button 
              type="submit"
              disabled={isLoading}
              className="w-full py-3 bg-[#00a884] hover:bg-[#06cf9c] disabled:bg-[#00a884]/50 text-white font-medium rounded-lg flex items-center justify-center gap-2 transition-colors"
            >
              {isLoading ? (
                <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              ) : (
                <>
                  Create Account
                  <ArrowRight className="w-5 h-5" />
                </>
              )}
            </button>
          </form>

          <div className="mt-6 text-center">
            <button 
              onClick={onSwitchToLogin}
              className="text-[#00a884] hover:underline text-sm"
            >
              Already have an account? Sign in
            </button>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
