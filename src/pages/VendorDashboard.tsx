import { useState, useEffect, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { LogOut, Plus, Rocket, Power, Bot, X, BarChart3, Package, ShoppingBag, TrendingUp, Star } from 'lucide-react';
import ConfirmDialog from '../components/ConfirmDialog';
import api from '../services/api';
import { showToast } from '../components/Toast';

interface Props { onLogout: () => void; onManageOrders: () => void; onManageData?: () => void; }

const EMOJI: Record<string, string> = { gym: '🏋️', restaurant: '🍽️', grocery: '🛒' };

function formatINR(n: number) {
  if (!n) return '₹0';
  const s = Math.round(n).toString();
  if (s.length <= 3) return `₹${s}`;
  const last3 = s.slice(-3);
  let rem = s.slice(0, -3);
  const g: string[] = [];
  while (rem.length > 0) { g.unshift(rem.slice(-2)); rem = rem.slice(0, -2); }
  return `₹${g.join(',')},${last3}`;
}

export default function VendorDashboard({ onLogout, onManageOrders, onManageData }: Props) {
  const [vendor, setVendor] = useState<any>(null);
  const [bots, setBots] = useState<any[]>([]);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showCreate, setShowCreate] = useState(false);
  const [createForm, setCreateForm] = useState({ bot_name: '', description: '', greeting: '', tone: 'friendly', language: 'English' });
  const [creating, setCreating] = useState(false);
  const [activeTab, setActiveTab] = useState<'overview' | 'bots'>('overview');
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const [showTestConsole, setShowTestConsole] = useState<number | null>(null);
  const [testMsg, setTestMsg] = useState('hello');
  const [testResult, setTestResult] = useState<any>(null);
  const [testing, setTesting] = useState(false);

  const load = useCallback(async () => {
    try {
      const [v, b, a] = await Promise.all([api.vendorMgmtMe(), api.vendorListBots(), api.vendorAnalytics()]);
      setVendor(v); setBots(b); setAnalytics(a);
    } catch {} finally { setLoading(false); }
  }, []);

  useEffect(() => { load(); }, [load]);

  const handleCreate = async () => {
    if (!createForm.bot_name.trim()) return showToast('Bot name is required', '❌', 'warning');
    setCreating(true);
    try {
      await api.vendorCreateBot(createForm);
      showToast('Bot created!', '🤖', 'success', 'Bot Created');
      setShowCreate(false); setCreateForm({ bot_name: '', description: '', greeting: '', tone: 'friendly', language: 'English' }); load();
    } catch (e: any) { showToast(typeof e.detail === 'string' ? e.detail : 'Failed', '❌', 'warning'); }
    finally { setCreating(false); }
  };

  const handleDeploy = async (id: number) => { try { await api.vendorDeployBot(id); showToast('Bot deployed!', '🚀', 'success'); load(); } catch {} };
  const handleDeactivate = async (id: number) => { try { await api.vendorDeactivateBot(id); showToast('Deactivated', '⏸️', 'info'); load(); } catch {} };
  const handleTestBot = async (botId: number) => {
    setTesting(true); setTestResult(null);
    try { const r = await api.vendorTestBot(botId, testMsg); setTestResult(r); }
    catch { showToast('Test failed', '❌', 'warning'); }
    finally { setTesting(false); }
  };

  if (loading) return <div className="min-h-screen bg-[#111b21] flex items-center justify-center"><div className="w-8 h-8 border-2 border-[#00a884]/30 border-t-[#00a884] rounded-full animate-spin" /></div>;

  const category = vendor?.category || vendor?.vendor_type || '';
  const emoji = EMOJI[category] || '📊';
  const a = analytics || {};

  return (
    <div className="min-h-screen bg-[#111b21] text-[#e9edef]">
      {/* Header */}
      <header className="bg-[#202c33] border-b border-[#2a3942] sticky top-0 z-50">
        <div className="max-w-6xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">{emoji}</span>
            <div>
              <h1 className="text-lg font-bold">{vendor?.business_name}</h1>
              <p className="text-xs text-[#8696a0]">{category.charAt(0).toUpperCase() + category.slice(1)} • {vendor?.location || ''}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {onManageData && <button onClick={onManageData} className="px-3 py-1.5 text-xs text-[#d1d7db] border border-[#3b4a54] rounded-lg hover:bg-[#2a3942]">📦 Data</button>}
            <button onClick={onManageOrders} className="px-3 py-1.5 text-xs text-[#00a884] border border-[#00a884]/30 rounded-lg hover:bg-[#00a884]/10">📋 Orders</button>
            <button onClick={() => setShowLogoutConfirm(true)} className="p-2 text-red-400 hover:bg-red-500/10 rounded-lg"><LogOut className="w-5 h-5" /></button>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <div className="max-w-6xl mx-auto px-4 pt-4">
        <div className="flex gap-1 border-b border-[#2a3942]">
          {(['overview', 'bots'] as const).map(t => (
            <button key={t} onClick={() => setActiveTab(t)}
              className={`px-4 py-2 text-sm font-medium capitalize border-b-2 -mb-[1px] transition-colors ${activeTab === t ? 'text-[#00a884] border-[#00a884]' : 'text-[#8696a0] border-transparent hover:text-[#e9edef]'}`}>{t === 'overview' ? '📊 Analytics' : '🤖 Bots'}</button>
          ))}
        </div>
      </div>

      <main className="max-w-6xl mx-auto px-4 py-6">
        {/* ── ANALYTICS TAB ── */}
        {activeTab === 'overview' && (
          <div className="space-y-6">
            {/* Stat cards */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
              <StatCard icon={<Package className="w-5 h-5" />} label={category === 'gym' ? 'Plans & Trainers' : 'Total Products'} value={a.total_products || 0} />
              <StatCard icon={<ShoppingBag className="w-5 h-5" />} label="Total Orders" value={a.total_orders || 0} />
              <StatCard icon={<TrendingUp className="w-5 h-5" />} label="Revenue" value={formatINR(a.total_revenue || 0)} color="text-[#00a884]" />
              <StatCard icon={<Bot className="w-5 h-5" />} label="Active Bots" value={a.active_bots || 0} color="text-blue-400" />
            </div>

            {/* Order breakdown */}
            {(a.total_orders > 0 || a.pending_orders > 0) && (
              <div className="grid grid-cols-3 gap-4">
                <div className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942] text-center">
                  <p className="text-2xl font-bold text-yellow-400">{a.pending_orders || 0}</p>
                  <p className="text-xs text-[#8696a0] mt-1">Pending</p>
                </div>
                <div className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942] text-center">
                  <p className="text-2xl font-bold text-green-400">{a.completed_orders || 0}</p>
                  <p className="text-xs text-[#8696a0] mt-1">Completed</p>
                </div>
                <div className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942] text-center">
                  <p className="text-2xl font-bold text-red-400">{a.cancelled_orders || 0}</p>
                  <p className="text-xs text-[#8696a0] mt-1">Cancelled</p>
                </div>
              </div>
            )}

            <div className="grid md:grid-cols-2 gap-6">
              {/* Products by category */}
              {a.products_by_category && Object.keys(a.products_by_category).length > 0 && (
                <div className="bg-[#202c33] rounded-xl p-5 border border-[#2a3942]">
                  <h3 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-4 flex items-center gap-2"><BarChart3 className="w-4 h-4" /> Products by Category</h3>
                  <div className="space-y-3">
                    {Object.entries(a.products_by_category).map(([cat, count]: [string, any]) => {
                      const max = Math.max(...Object.values(a.products_by_category) as number[]);
                      const pct = max > 0 ? (count / max) * 100 : 0;
                      return (
                        <div key={cat}>
                          <div className="flex justify-between text-sm mb-1">
                            <span className="text-[#d1d7db]">{cat}</span>
                            <span className="text-[#8696a0]">{count}</span>
                          </div>
                          <div className="w-full h-2 bg-[#2a3942] rounded-full overflow-hidden">
                            <motion.div initial={{ width: 0 }} animate={{ width: `${pct}%` }} transition={{ duration: 0.8 }}
                              className="h-full bg-[#00a884] rounded-full" />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}

              {/* Best selling */}
              {a.best_selling && a.best_selling.length > 0 && (
                <div className="bg-[#202c33] rounded-xl p-5 border border-[#2a3942]">
                  <h3 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-4 flex items-center gap-2"><Star className="w-4 h-4" /> Best Selling</h3>
                  <div className="space-y-3">
                    {a.best_selling.map((item: any, i: number) => (
                      <div key={i} className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                          <span className="w-6 h-6 bg-[#00a884]/20 text-[#00a884] rounded-full flex items-center justify-center text-xs font-bold">{i + 1}</span>
                          <div>
                            <p className="text-sm text-[#e9edef]">{item.name}</p>
                            <p className="text-xs text-[#8696a0]">{formatINR(item.price)}{item.unit ? `/${item.unit}` : ''}</p>
                          </div>
                        </div>
                        <span className="text-sm text-[#00a884] font-medium">{item.total_sold} sold</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* Bot details */}
            {a.bots && a.bots.length > 0 && (
              <div className="bg-[#202c33] rounded-xl p-5 border border-[#2a3942]">
                <h3 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-4 flex items-center gap-2"><Bot className="w-4 h-4" /> Your Bots</h3>
                {a.bots.map((b: any) => (
                  <div key={b.id} className="flex items-center justify-between py-2 border-b border-[#2a3942]/50 last:border-0">
                    <div className="flex items-center gap-3">
                      <span className="text-xl">{EMOJI[b.category] || '🤖'}</span>
                      <div>
                        <p className="text-sm text-[#e9edef] font-medium">{b.name}</p>
                        <p className="text-xs text-[#8696a0]">{b.deployed_at ? `Deployed ${new Date(b.deployed_at).toLocaleDateString()}` : 'Not deployed'}</p>
                      </div>
                    </div>
                    <span className={`text-xs px-2 py-1 rounded-full border ${b.status === 'active' ? 'bg-green-500/10 text-green-400 border-green-500/30' : b.status === 'draft' ? 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30' : 'bg-red-500/10 text-red-400 border-red-500/30'}`}>
                      {b.status}
                    </span>
                  </div>
                ))}
              </div>
            )}

            {/* Empty state */}
            {(!a.total_products && !a.total_orders) && (
              <div className="text-center py-12 text-[#8696a0]">
                <BarChart3 className="w-12 h-12 mx-auto mb-4 opacity-30" />
                <p className="text-lg mb-2">No analytics data yet</p>
                <p className="text-sm">Add products and deploy your bot to start seeing analytics.</p>
              </div>
            )}
          </div>
        )}

        {/* ── BOTS TAB ── */}
        {activeTab === 'bots' && (
          <div className="space-y-4">
            <div className="flex justify-end">
              <button onClick={() => setShowCreate(true)} className="px-4 py-2 text-sm bg-[#00a884] hover:bg-[#06cf9c] text-white rounded-lg flex items-center gap-2"><Plus className="w-4 h-4" /> New Bot</button>
            </div>

            {bots.length === 0 ? (
              <div className="flex flex-col items-center py-16 text-center">
                <Bot className="w-16 h-16 text-[#8696a0] opacity-30 mb-4" />
                <h2 className="text-xl text-[#e9edef] mb-2">No bots yet</h2>
                <p className="text-[#8696a0] text-sm mb-6">Create an AI bot to serve your customers.</p>
                <button onClick={() => setShowCreate(true)} className="px-6 py-3 bg-[#00a884] text-white rounded-xl flex items-center gap-2"><Plus className="w-5 h-5" /> Create Bot</button>
              </div>
            ) : (
              bots.map(bot => (
                <div key={bot.id} className="bg-[#202c33] rounded-xl border border-[#2a3942] p-5">
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-14 h-14 rounded-full bg-[#00a884] flex items-center justify-center text-2xl">{EMOJI[bot.category] || '🤖'}</div>
                      <div>
                        <h3 className="text-lg font-semibold">{bot.bot_name}</h3>
                        <p className="text-[#8696a0] text-sm">{bot.category} bot</p>
                        {bot.description && <p className="text-[#667781] text-xs mt-1 max-w-md">{bot.description}</p>}
                      </div>
                    </div>
                    <span className={`text-xs px-3 py-1 rounded-full border ${bot.status === 'active' ? 'bg-green-500/10 text-green-400 border-green-500/30' : bot.status === 'draft' ? 'bg-yellow-500/10 text-yellow-400 border-yellow-500/30' : 'bg-red-500/10 text-red-400 border-red-500/30'}`}>
                      {bot.status === 'active' ? '● Active' : bot.status === 'draft' ? '● Draft' : '● Inactive'}
                    </span>
                  </div>
                  <div className="flex gap-2 mt-4 pt-4 border-t border-[#2a3942]">
                    {bot.status === 'draft' && <button onClick={() => handleDeploy(bot.id)} className="px-4 py-2 text-sm bg-[#00a884] text-white rounded-lg flex items-center gap-2"><Rocket className="w-4 h-4" /> Deploy</button>}
                    {bot.status === 'active' && <button onClick={() => handleDeactivate(bot.id)} className="px-4 py-2 text-sm text-red-400 border border-red-500/30 rounded-lg hover:bg-red-500/10 flex items-center gap-2"><Power className="w-4 h-4" /> Deactivate</button>}
                    {bot.status === 'inactive' && <button onClick={() => handleDeploy(bot.id)} className="px-4 py-2 text-sm text-[#00a884] border border-[#00a884]/30 rounded-lg hover:bg-[#00a884]/10 flex items-center gap-2"><Rocket className="w-4 h-4" /> Re-deploy</button>}
                    <button onClick={() => { setShowTestConsole(bot.id); setTestMsg('hello'); setTestResult(null); }}
                      className="px-4 py-2 text-sm text-[#d1d7db] border border-[#3b4a54] rounded-lg hover:bg-[#2a3942] flex items-center gap-2">
                      🧪 Test Bot
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        )}
      </main>

      {/* Create Bot Modal */}
      <AnimatePresence>
        {showCreate && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
            <motion.div initial={{ scale: 0.95, y: 20 }} animate={{ scale: 1, y: 0 }} exit={{ scale: 0.95, y: 20 }}
              className="bg-[#202c33] rounded-xl w-full max-w-md shadow-2xl border border-[#2a3942]">
              <div className="flex items-center justify-between p-4 border-b border-[#2a3942]">
                <h2 className="text-lg font-semibold">Create New Bot</h2>
                <button onClick={() => setShowCreate(false)} className="p-1 text-[#8696a0] hover:text-[#e9edef]"><X className="w-5 h-5" /></button>
              </div>
              <div className="p-4 space-y-3">
                <div className="bg-[#182229] rounded-lg p-3 text-xs text-[#8696a0]">
                  <span className="text-[#00a884] font-medium">Category: </span>{category.charAt(0).toUpperCase() + category.slice(1)}
                </div>
                <div className="flex gap-2">
                  <input placeholder="Bot Name" value={createForm.bot_name} onChange={e => setCreateForm(p => ({ ...p, bot_name: e.target.value }))}
                    className="flex-1 bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" />
                  <button type="button" onClick={() => setCreateForm(p => ({ ...p, bot_name: vendor?.business_name || '' }))}
                    className="px-3 py-2 text-[10px] font-medium text-[#00a884] bg-[#00a884]/10 border border-[#00a884]/30 rounded-lg hover:bg-[#00a884]/20 whitespace-nowrap">Same as store</button>
                </div>
                <textarea placeholder="Description" value={createForm.description} onChange={e => setCreateForm(p => ({ ...p, description: e.target.value }))}
                  className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884] h-20 resize-none" />
                <input placeholder="Greeting message" value={createForm.greeting} onChange={e => setCreateForm(p => ({ ...p, greeting: e.target.value }))}
                  className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]" />
                <select value={createForm.tone} onChange={e => setCreateForm(p => ({ ...p, tone: e.target.value }))}
                  className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]">
                  <option value="friendly">Friendly</option><option value="professional">Professional</option><option value="casual">Casual</option>
                </select>
              </div>
              <div className="p-4 border-t border-[#2a3942] flex gap-3 justify-end">
                <button onClick={() => setShowCreate(false)} className="px-4 py-2 text-sm text-[#8696a0]">Cancel</button>
                <button onClick={handleCreate} disabled={creating} className="px-6 py-2 text-sm bg-[#00a884] hover:bg-[#06cf9c] disabled:opacity-50 text-white rounded-lg">
                  {creating ? 'Creating...' : 'Create Bot'}
                </button>
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Test Console Modal */}
      <AnimatePresence>
        {showTestConsole && (
          <motion.div initial={{opacity:0}} animate={{opacity:1}} exit={{opacity:0}} className="fixed inset-0 bg-black/60 z-50 flex items-center justify-center p-4">
            <motion.div initial={{scale:0.95}} animate={{scale:1}} exit={{scale:0.95}}
              className="bg-[#202c33] rounded-xl w-full max-w-lg shadow-2xl border border-[#2a3942] max-h-[80vh] overflow-y-auto">
              <div className="flex items-center justify-between p-4 border-b border-[#2a3942]">
                <h2 className="text-lg font-semibold text-[#e9edef]">🧪 Bot Test Console</h2>
                <button onClick={() => setShowTestConsole(null)} className="p-1 text-[#8696a0] hover:text-[#e9edef]"><X className="w-5 h-5"/></button>
              </div>
              <div className="p-4 space-y-4">
                <div className="flex gap-2">
                  <input value={testMsg} onChange={e => setTestMsg(e.target.value)} placeholder="Type a test message..."
                    className="flex-1 bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:border-[#00a884]"
                    onKeyDown={e => { if (e.key === 'Enter') handleTestBot(showTestConsole); }} />
                  <button onClick={() => handleTestBot(showTestConsole)} disabled={testing}
                    className="px-4 py-2 text-sm bg-[#00a884] text-white rounded-lg disabled:opacity-50">
                    {testing ? '...' : 'Test'}
                  </button>
                </div>
                {testResult && (
                  <div className="space-y-3">
                    <div className="bg-[#182229] rounded-lg p-4 border border-[#2a3942] space-y-2 text-sm">
                      <Row label="Bot Name" value={testResult.bot_name} />
                      <Row label="Category" value={testResult.category} />
                      <Row label="Status" value={testResult.status} />
                      <Row label="Vendor" value={testResult.vendor_name} />
                      <Row label="Greeting" value={testResult.greeting || '(default)'} />
                      <Row label="Tone" value={testResult.tone} />
                    </div>
                    <div className="bg-[#182229] rounded-lg p-4 border border-[#2a3942] space-y-2 text-sm">
                      <p className="text-[#00a884] text-xs font-semibold uppercase tracking-wider mb-2">Intent Analysis</p>
                      <Row label="Test Message" value={`"${testResult.test_message}"`} />
                      {testResult.normalized_message !== testResult.test_message && (
                        <Row label="Normalized" value={`"${testResult.normalized_message}"`} />
                      )}
                      <Row label="Language" value={testResult.detected_language || 'en'} />
                      <Row label="Detected Intent" value={testResult.detected_intent} highlight />
                      <Row label="Confidence" value={testResult.confidence_pct || `${(testResult.confidence * 100).toFixed(1)}%`}
                        highlight={testResult.confidence >= 0.7} warn={testResult.confidence < 0.4} />
                      <Row label="Action Intent" value={testResult.is_action_intent ? 'Yes (backend handler)' : 'No (informational)'} />
                      <Row label="Processing Mode" value={testResult.processing_mode || 'N/A'} />
                      <Row label="Entities" value={Object.keys(testResult.entities || {}).length > 0 ? JSON.stringify(testResult.entities) : '(none)'} />
                    </div>
                    {testResult.confidence < 0.4 && (
                      <div className="bg-yellow-900/20 border border-yellow-800/30 rounded-lg p-3 text-xs text-yellow-400">
                        ⚠️ Very low confidence — bot will use AI-direct mode. Add more training patterns for "{testResult.detected_intent}".
                      </div>
                    )}
                    {testResult.confidence >= 0.4 && testResult.confidence < 0.7 && !testResult.is_action_intent && (
                      <div className="bg-blue-900/20 border border-blue-800/30 rounded-lg p-3 text-xs text-blue-400">
                        ℹ️ Medium confidence — AI-direct mode will handle. Consider adding more patterns if this should be a specific intent.
                      </div>
                    )}
                  </div>
                )}
                {!testResult && !testing && (
                  <div className="text-center py-6 text-[#8696a0] text-sm">
                    Type a message and click Test to see how the bot processes it.
                  </div>
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      <ConfirmDialog
        open={showLogoutConfirm}
        title="Logout"
        message="Are you sure you want to logout from the vendor panel?"
        confirmLabel="Logout"
        cancelLabel="Stay"
        danger
        onConfirm={() => { setShowLogoutConfirm(false); onLogout(); }}
        onCancel={() => setShowLogoutConfirm(false)}
      />
    </div>
  );
}

function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: any; color?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942]">
      <div className="flex items-center gap-2 mb-1 text-[#8696a0]">{icon}<span className="text-xs font-medium uppercase tracking-wider">{label}</span></div>
      <p className={`text-2xl font-bold ${color || 'text-[#e9edef]'}`}>{value ?? 0}</p>
    </motion.div>
  );
}

function Row({ label, value, highlight, warn }: { label: string; value: string; highlight?: boolean; warn?: boolean }) {
  return (
    <div className="flex justify-between items-start">
      <span className="text-[#8696a0]">{label}:</span>
      <span className={`text-right max-w-[60%] break-all ${warn ? 'text-yellow-400' : highlight ? 'text-[#00a884] font-medium' : 'text-[#e9edef]'}`}>
        {value || '—'}
      </span>
    </div>
  );
}
