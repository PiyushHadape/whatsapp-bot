import { useState, useEffect } from 'react';
import { AnimatePresence } from 'framer-motion';
import { AuthProvider, useAuth } from './context/AuthContext';
import Loading from './components/Loading';
import Login from './pages/Login';
import Register from './pages/Register';
import Chat from './pages/Chat';
import VendorLogin from './pages/VendorLogin';
import VendorRegister from './pages/VendorRegister';
import VendorDashboard from './pages/VendorDashboard';
import VendorPanel from './pages/VendorPanel';
import VendorDataManager from './pages/VendorDataManager';
import VendorWelcome from './components/VendorWelcome';
import BackendStatus from './components/BackendStatus';
import ToastContainer from './components/Toast';
import api from './services/api';

type AuthView = 'login' | 'register';
type VendorView = 'login' | 'register' | 'dashboard' | 'orders' | 'data';

function AppContent() {
  const { isAuthenticated, isLoading } = useAuth();
  const [showSplash, setShowSplash] = useState(true);
  const [authView, setAuthView] = useState<AuthView>('login');
  const [appMode, setAppMode] = useState<'user' | 'vendor'>('user');
  const [vendorView, setVendorView] = useState<VendorView>('login');
  const [vendorLoggedIn, setVendorLoggedIn] = useState(false);
  const [vendorChecked, setVendorChecked] = useState(false);
  const [showVendorWelcome, setShowVendorWelcome] = useState(false);
  const [vendorWelcomeData, setVendorWelcomeData] = useState<any>(null);

  useEffect(() => {
    const timer = setTimeout(() => setShowSplash(false), 3000);
    return () => clearTimeout(timer);
  }, []);

  useEffect(() => {
    if (appMode === 'vendor' && !vendorChecked) {
      api.vendorMgmtMe()
        .then(() => { setVendorLoggedIn(true); setVendorChecked(true); setVendorView('dashboard'); })
        .catch(() => { setVendorLoggedIn(false); setVendorChecked(true); setVendorView('login'); });
    }
  }, [appMode, vendorChecked]);

  if (showSplash || isLoading) return <Loading />;

  // Vendor flow
  if (appMode === 'vendor') {
    // Welcome splash after registration
    if (showVendorWelcome && vendorWelcomeData) {
      return (
        <AnimatePresence>
          <VendorWelcome
            vendorName={vendorWelcomeData.business_name || ''}
            ownerName={vendorWelcomeData.owner_name || ''}
            category={vendorWelcomeData.category || ''}
          />
        </AnimatePresence>
      );
    }

    if (vendorLoggedIn) {
      if (vendorView === 'orders') {
        return (
          <>
            <VendorPanel onLogout={async () => {
              try { await api.vendorMgmtLogout(); } catch {}
              setVendorLoggedIn(false); setVendorChecked(false); setVendorView('login');
            }} />
            <button onClick={() => setVendorView('dashboard')}
              className="fixed bottom-4 left-4 z-[100] px-4 py-2 text-xs font-medium text-[#8696a0] bg-[#202c33] border border-[#3b4a54] rounded-full hover:text-[#e9edef] hover:border-[#00a884] transition-colors">
              ← Dashboard
            </button>
            <BackendStatus />
          </>
        );
      }
      if (vendorView === 'data') {
        // Need vendor category — fetch from state or API
        const vendorCat = sessionStorage.getItem('vendor_category') || 'grocery';
        return (
          <>
            <VendorDataManager category={vendorCat} onBack={() => setVendorView('dashboard')} />
            <BackendStatus />
          </>
        );
      }
      return (
        <>
          <VendorDashboard
            onLogout={async () => {
              try { await api.vendorMgmtLogout(); } catch {}
              setVendorLoggedIn(false); setVendorChecked(false); setVendorView('login');
            }}
            onManageOrders={() => setVendorView('orders')}
            onManageData={() => {
              // Store vendor category for the data manager
              api.vendorMgmtMe().then((v: any) => {
                sessionStorage.setItem('vendor_category', v.category || v.vendor_type || 'grocery');
                setVendorView('data');
              }).catch(() => setVendorView('data'));
            }}
          />
          <BackendStatus />
        </>
      );
    }

    if (vendorView === 'register') {
      return (
        <>
          <VendorRegister
            onSuccess={(vendorData?: any) => {
              if (vendorData) {
                // Auto-login: registration endpoint now sets the session cookie
                setVendorWelcomeData(vendorData);
                setShowVendorWelcome(true);
                setTimeout(() => {
                  setShowVendorWelcome(false);
                  setVendorLoggedIn(true);
                  setVendorChecked(true);
                  setVendorView('dashboard');
                }, 3500);
              } else {
                setVendorView('login');
              }
            }}
            onBackToLogin={() => setVendorView('login')}
          />
          <BackendStatus />
        </>
      );
    }

    return (
      <>
        <VendorLogin
          onLogin={() => { setVendorLoggedIn(true); setVendorChecked(true); setVendorView('dashboard'); }}
          onBackToUser={() => { setAppMode('user'); setVendorChecked(false); }}
          onRegister={() => setVendorView('register')}
        />
        <BackendStatus />
      </>
    );
  }

  // User flow
  return (
    <>
      {isAuthenticated ? (
        <Chat />
      ) : (
        <AnimatePresence mode="wait">
          {authView === 'login' ? (
            <Login key="login" onSwitchToRegister={() => setAuthView('register')} />
          ) : (
            <Register key="register" onSwitchToLogin={() => setAuthView('login')} onSuccess={() => setAuthView('login')} />
          )}
        </AnimatePresence>
      )}
      {!isAuthenticated && (
        <button onClick={() => { setAppMode('vendor'); setVendorChecked(false); }}
          className="fixed bottom-4 right-4 z-[100] px-4 py-2 text-xs font-medium text-[#8696a0] bg-[#202c33] border border-[#3b4a54] rounded-full hover:text-[#e9edef] hover:border-[#00a884] transition-colors">
          🏢 Vendor Portal
        </button>
      )}
      <BackendStatus />
    </>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppContent />
      <ToastContainer />
    </AuthProvider>
  );
}
