import { useState, useEffect, useCallback, useRef } from 'react';
import { motion } from 'framer-motion';
import {
  LogOut, RefreshCw, Users, ShoppingBag, TrendingUp, Package,
  Clock, CheckCircle2, Truck, XCircle, ChefHat, AlertTriangle
} from 'lucide-react';
import api from '../services/api';
import { showToast } from '../components/Toast';

interface VendorPanelProps {
  onLogout: () => void;
}

const STATUS_COLORS: Record<string, string> = {
  pending: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
  confirmed: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
  preparing: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
  processing: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
  ready: 'bg-green-500/20 text-green-400 border-green-500/30',
  shipped: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
  delivered: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
  cancelled: 'bg-red-500/20 text-red-400 border-red-500/30',
  completed: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30',
};

const STATUS_ICONS: Record<string, any> = {
  pending: Clock,
  confirmed: CheckCircle2,
  preparing: ChefHat,
  processing: Package,
  ready: CheckCircle2,
  shipped: Truck,
  delivered: CheckCircle2,
  cancelled: XCircle,
};

function formatINR(amount: number) {
  if (amount == null) return '₹0';
  const n = Math.round(amount);
  const s = n.toString();
  if (s.length <= 3) return `₹${s}`;
  const last3 = s.slice(-3);
  let remaining = s.slice(0, -3);
  const groups: string[] = [];
  while (remaining.length > 0) {
    groups.unshift(remaining.slice(-2));
    remaining = remaining.slice(0, -2);
  }
  return `₹${groups.join(',')},${last3}`;
}

export default function VendorPanel({ onLogout }: VendorPanelProps) {
  const [vendor, setVendor] = useState<any>(null);
  const [dashboard, setDashboard] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [activeTab, setActiveTab] = useState<'overview' | 'orders' | 'details'>('overview');
  const prevOrderCountRef = useRef<number | null>(null);

  const loadDashboard = useCallback(async () => {
    try {
      // Try new vendor endpoint first, fall back to old
      let v;
      try { v = await api.vendorMgmtMe(); } catch { v = await api.vendorMe(); }
      const d = await api.vendorDashboard();
      setVendor(v);

      // Check for new orders (toast notification)
      const orders = d.orders || [];
      const pendingCount = orders.filter((o: any) => o.status === 'pending_vendor' || o.status === 'pending').length;
      if (prevOrderCountRef.current !== null && pendingCount > prevOrderCountRef.current) {
        const diff = pendingCount - prevOrderCountRef.current;
        showToast(`${diff} new order${diff > 1 ? 's' : ''} received! Tap to review.`, '🔔', 'success', 'New Order');
      }
      prevOrderCountRef.current = pendingCount;

      setDashboard(d);
    } catch (err) {
      console.error('Failed to load dashboard:', err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => { loadDashboard(); }, [loadDashboard]);

  useEffect(() => {
    const interval = setInterval(() => loadDashboard(), 5000);
    return () => clearInterval(interval);
  }, [loadDashboard]);

  const handleRefresh = () => {
    setRefreshing(true);
    loadDashboard();
  };

  const handleUpdateStatus = async (orderId: number, status: string, message?: string) => {
    try {
      await api.vendorUpdateOrderStatus(orderId, status, message);
      showToast(`Order #${orderId} status changed to ${status}`, '✅', 'success', 'Order Updated');
      loadDashboard();
    } catch (err) {
      console.error('Failed to update order:', err);
      showToast('Something went wrong. Please try again.', '❌', 'warning', 'Error');
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-[#111b21] flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-[#00a884]/30 border-t-[#00a884] rounded-full animate-spin" />
      </div>
    );
  }

  const vendorType = vendor?.category || vendor?.vendor_type;
  const stats = dashboard?.stats || {};
  const orders = dashboard?.orders || [];
  const members = dashboard?.members || [];
  const payments = dashboard?.payments || [];
  const reservations = dashboard?.reservations || [];
  const lowStock = dashboard?.low_stock || [];

  const emojiMap: Record<string, string> = { gym: '🏋️', restaurant: '🍽️', grocery: '🛒' };
  const EMOJI = emojiMap[vendorType] || '📊';
  const TITLE = vendor?.business_name || vendor?.name || 'Vendor';

  const statusActions: Record<string, string[]> = {
    restaurant: ['confirmed', 'preparing', 'ready', 'delivered', 'cancelled'],
    grocery: ['confirmed', 'processing', 'shipped', 'delivered', 'cancelled'],
  };

  return (
    <div className="min-h-screen bg-[#111b21] text-[#e9edef]">
      {/* Header */}
      <header className="bg-[#202c33] border-b border-[#2a3942] sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 py-3 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="text-2xl">{EMOJI}</span>
            <div>
              <h1 className="text-lg font-bold text-[#e9edef]">{TITLE} — Vendor Panel</h1>
              <p className="text-xs text-[#8696a0]">Logged in as {vendor?.name}</p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button onClick={handleRefresh} disabled={refreshing}
              className="p-2 text-[#8696a0] hover:text-[#e9edef] hover:bg-[#2a3942] rounded-lg transition-colors">
              <RefreshCw className={`w-5 h-5 ${refreshing ? 'animate-spin' : ''}`} />
            </button>
            <button onClick={onLogout}
              className="px-4 py-2 text-sm text-red-400 hover:bg-red-500/10 rounded-lg flex items-center gap-2 transition-colors">
              <LogOut className="w-4 h-4" /> Logout
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-6 space-y-6">
        {/* Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          {vendorType === 'gym' && (
            <>
              <StatCard icon={<Users className="w-5 h-5" />} label="Total Members" value={stats.total_members} />
              <StatCard icon={<CheckCircle2 className="w-5 h-5" />} label="Active Members" value={stats.active_members} color="text-green-400" />
              <StatCard icon={<XCircle className="w-5 h-5" />} label="Expired" value={stats.expired_members} color="text-red-400" />
              <StatCard icon={<TrendingUp className="w-5 h-5" />} label="Total Revenue" value={formatINR(stats.total_revenue)} color="text-[#00a884]" />
            </>
          )}
          {vendorType === 'restaurant' && (
            <>
              <StatCard icon={<ShoppingBag className="w-5 h-5" />} label="Total Orders" value={stats.total_orders} />
              <StatCard icon={<Clock className="w-5 h-5" />} label="Pending" value={stats.pending_orders} color="text-yellow-400" />
              <StatCard icon={<CheckCircle2 className="w-5 h-5" />} label="Completed" value={stats.completed_orders} color="text-green-400" />
              <StatCard icon={<TrendingUp className="w-5 h-5" />} label="Revenue" value={formatINR(stats.total_revenue)} color="text-[#00a884]" />
            </>
          )}
          {vendorType === 'grocery' && (
            <>
              <StatCard icon={<ShoppingBag className="w-5 h-5" />} label="Total Orders" value={stats.total_orders} />
              <StatCard icon={<Clock className="w-5 h-5" />} label="Pending" value={stats.pending_orders} color="text-yellow-400" />
              <StatCard icon={<CheckCircle2 className="w-5 h-5" />} label="Completed" value={stats.completed_orders} color="text-green-400" />
              <StatCard icon={<TrendingUp className="w-5 h-5" />} label="Revenue" value={formatINR(stats.total_revenue)} color="text-[#00a884]" />
            </>
          )}
        </div>

        {/* Low stock alert for grocery */}
        {vendorType === 'grocery' && lowStock.length > 0 && (
          <div className="bg-yellow-500/10 border border-yellow-500/20 rounded-xl p-4">
            <div className="flex items-center gap-2 mb-2 text-yellow-400">
              <AlertTriangle className="w-5 h-5" />
              <span className="font-semibold text-sm">Low Stock Alerts ({lowStock.length})</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {lowStock.map((p: any) => (
                <span key={p.id} className="text-xs bg-yellow-500/10 text-yellow-300 px-3 py-1 rounded-full border border-yellow-500/20">
                  {p.name}: {p.stock} {p.unit}
                </span>
              ))}
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-2 border-b border-[#2a3942] pb-0">
          {['overview', ...(vendorType !== 'gym' ? ['orders'] : []), 'details'].map(tab => (
            <button key={tab} onClick={() => setActiveTab(tab as any)}
              className={`px-4 py-2 text-sm font-medium capitalize transition-colors border-b-2 -mb-[2px] ${
                activeTab === tab
                  ? 'text-[#00a884] border-[#00a884]'
                  : 'text-[#8696a0] border-transparent hover:text-[#e9edef]'
              }`}
            >{tab}</button>
          ))}
        </div>

        {/* Tab Content */}
        {activeTab === 'overview' && (
          <div className="space-y-4">
            {/* RESTAURANT / GROCERY: Recent orders */}
            {(vendorType === 'restaurant' || vendorType === 'grocery') && (
              <div>
                <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-3">Recent Orders</h2>
                <div className="space-y-3">
                  {orders.length === 0 && <p className="text-[#8696a0] text-sm">No orders yet.</p>}
                  {orders.slice(0, 10).map((o: any) => (
                    <OrderCard key={o.id} order={o} actions={statusActions[vendorType] || []} onUpdate={handleUpdateStatus} />
                  ))}
                </div>
              </div>
            )}

            {/* GYM: Recent members */}
            {vendorType === 'gym' && (
              <div>
                <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-3">Recent Members</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-[#8696a0] border-b border-[#2a3942]">
                        <th className="py-2 pr-4">User</th>
                        <th className="py-2 pr-4">Plan</th>
                        <th className="py-2 pr-4">Expires</th>
                        <th className="py-2 pr-4">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {members.slice(0, 15).map((m: any) => (
                        <tr key={m.id} className="border-b border-[#2a3942]/50 hover:bg-[#202c33] transition-colors">
                          <td className="py-3 pr-4">
                            <p className="text-[#e9edef]">{m.user}</p>
                            <p className="text-[#8696a0] text-xs">{m.email}</p>
                          </td>
                          <td className="py-3 pr-4 text-[#d1d7db]">{m.plan}</td>
                          <td className="py-3 pr-4 text-[#d1d7db]">{m.end ? new Date(m.end).toLocaleDateString() : 'N/A'}</td>
                          <td className="py-3 pr-4">
                            <span className={`text-xs px-2 py-1 rounded-full border ${m.is_active ? STATUS_COLORS.confirmed : STATUS_COLORS.cancelled}`}>
                              {m.is_active ? 'Active' : 'Expired'}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* RESTAURANT: Reservations */}
            {vendorType === 'restaurant' && reservations.length > 0 && (
              <div>
                <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-3">Upcoming Reservations</h2>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {reservations.map((r: any) => (
                    <div key={r.id} className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942]">
                      <div className="flex justify-between items-start mb-2">
                        <span className="text-[#e9edef] font-medium">{r.user}</span>
                        <span className={`text-xs px-2 py-1 rounded-full border ${STATUS_COLORS[r.status] || STATUS_COLORS.pending}`}>{r.status}</span>
                      </div>
                      <div className="text-sm text-[#8696a0] space-y-1">
                        <p>📅 {new Date(r.date).toLocaleDateString()} at {r.time}</p>
                        <p>👥 Party of {r.party_size}</p>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {activeTab === 'orders' && (vendorType === 'restaurant' || vendorType === 'grocery') && (
          <div className="space-y-3">
            <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-1">All Orders</h2>
            {orders.length === 0 && <p className="text-[#8696a0] text-sm">No orders yet.</p>}
            {orders.map((o: any) => (
              <OrderCard key={o.id} order={o} actions={statusActions[vendorType] || []} onUpdate={handleUpdateStatus} />
            ))}
          </div>
        )}

        {activeTab === 'details' && (
          <div>
            {vendorType === 'gym' && (
              <>
                <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-3">Payment History</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="text-left text-[#8696a0] border-b border-[#2a3942]">
                        <th className="py-2 pr-4">#</th>
                        <th className="py-2 pr-4">User</th>
                        <th className="py-2 pr-4">Plan</th>
                        <th className="py-2 pr-4">Amount</th>
                        <th className="py-2 pr-4">Status</th>
                        <th className="py-2 pr-4">Date</th>
                      </tr>
                    </thead>
                    <tbody>
                      {payments.map((p: any) => (
                        <tr key={p.id} className="border-b border-[#2a3942]/50 hover:bg-[#202c33] transition-colors">
                          <td className="py-3 pr-4 text-[#8696a0]">#{p.id}</td>
                          <td className="py-3 pr-4 text-[#e9edef]">{p.user}</td>
                          <td className="py-3 pr-4 text-[#d1d7db]">{p.plan}</td>
                          <td className="py-3 pr-4 text-[#00a884] font-medium">{formatINR(p.amount)}</td>
                          <td className="py-3 pr-4">
                            <span className={`text-xs px-2 py-1 rounded-full border ${STATUS_COLORS[p.status] || STATUS_COLORS.confirmed}`}>{p.status}</span>
                          </td>
                          <td className="py-3 pr-4 text-[#8696a0]">{p.date ? new Date(p.date).toLocaleDateString() : ''}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}

            {(vendorType === 'restaurant' || vendorType === 'grocery') && (
              <>
                <h2 className="text-sm font-semibold text-[#8696a0] uppercase tracking-wider mb-3">Vendor Info</h2>
                <div className="bg-[#202c33] rounded-xl p-6 border border-[#2a3942] space-y-3 text-sm">
                  <p><span className="text-[#8696a0]">Name:</span> {vendor?.name}</p>
                  <p><span className="text-[#8696a0]">Username:</span> {vendor?.username}</p>
                  <p><span className="text-[#8696a0]">Type:</span> {vendor?.vendor_type}</p>
                  <p><span className="text-[#8696a0]">Total Revenue:</span> <span className="text-[#00a884] font-bold">{formatINR(stats.total_revenue)}</span></p>
                </div>
              </>
            )}
          </div>
        )}
      </main>
    </div>
  );
}


function StatCard({ icon, label, value, color }: { icon: React.ReactNode; label: string; value: any; color?: string }) {
  return (
    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
      className="bg-[#202c33] rounded-xl p-4 border border-[#2a3942]"
    >
      <div className="flex items-center gap-2 mb-1 text-[#8696a0]">
        {icon}
        <span className="text-xs font-medium uppercase tracking-wider">{label}</span>
      </div>
      <p className={`text-2xl font-bold ${color || 'text-[#e9edef]'}`}>{value ?? 0}</p>
    </motion.div>
  );
}


function OrderCard({ order, actions, onUpdate }: { order: any; actions: string[]; onUpdate: (id: number, s: string, msg?: string) => void }) {
  const [expanded, setExpanded] = useState(false);
  const [vendorMsg, setVendorMsg] = useState('');
  const StatusIcon = STATUS_ICONS[order.status] || Clock;
  const statusLabel = order.status === 'pending_vendor' ? 'Awaiting Confirmation' : order.status;

  return (
    <div className={`bg-[#202c33] rounded-xl border overflow-hidden ${order.status === 'pending_vendor' ? 'border-yellow-500/40' : 'border-[#2a3942]'}`}>
      <div className="p-4 cursor-pointer hover:bg-[#2a3942]/30 transition-colors" onClick={() => setExpanded(!expanded)}>
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center gap-3">
            <StatusIcon className="w-5 h-5 text-[#8696a0]" />
            <div>
              <span className="text-[#e9edef] font-medium">Order #{order.id}</span>
              {order.status === 'pending_vendor' && <span className="ml-2 text-[10px] px-2 py-0.5 bg-yellow-500/20 text-yellow-400 rounded-full border border-yellow-500/30">NEW</span>}
            </div>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-[#00a884] font-bold text-sm">{formatINR(order.total)}</span>
            <span className={`text-xs px-2 py-1 rounded-full border ${STATUS_COLORS[order.status] || STATUS_COLORS.pending}`}>
              {statusLabel}
            </span>
          </div>
        </div>
        <div className="flex items-center justify-between text-[#8696a0] text-xs">
          <div>
            <span className="text-[#d1d7db] font-medium">{order.user}</span>
            {order.email && <span className="ml-2">{order.email}</span>}
          </div>
          <div>
            {order.created_at ? new Date(order.created_at).toLocaleString() : ''}
            {order.type && <span className="ml-2">• {order.type}</span>}
          </div>
        </div>
      </div>

      {expanded && (
        <motion.div initial={{ height: 0, opacity: 0 }} animate={{ height: 'auto', opacity: 1 }}
          className="border-t border-[#2a3942] bg-[#1a262d]"
        >
          <div className="p-4 space-y-4">
            {/* Items */}
            <div>
              <p className="text-xs text-[#8696a0] uppercase tracking-wider mb-2">Order Items</p>
              {order.items?.map((item: any, i: number) => (
                <div key={i} className="flex justify-between text-sm py-1 border-b border-[#2a3942]/50 last:border-0">
                  <span className="text-[#d1d7db]">{item.quantity}{item.unit ? ` ${item.unit}` : 'x'} {item.name}</span>
                  <span className="text-[#8696a0]">{formatINR(item.price * item.quantity)}</span>
                </div>
              ))}
              <div className="flex justify-between text-sm pt-2 font-semibold">
                <span className="text-[#d1d7db]">Total</span>
                <span className="text-[#00a884]">{formatINR(order.total)}</span>
              </div>
            </div>

            {/* Vendor message input + status actions */}
            {actions.length > 0 && order.status !== 'delivered' && order.status !== 'cancelled' && (
              <div className="space-y-3">
                <div>
                  <p className="text-xs text-[#8696a0] uppercase tracking-wider mb-2">Message to Customer (optional)</p>
                  <input
                    type="text"
                    value={vendorMsg}
                    onChange={(e) => setVendorMsg(e.target.value)}
                    placeholder="e.g. Your order will arrive in 30 mins..."
                    className="w-full bg-[#2a3942] border border-[#3b4a54] text-[#d1d7db] text-sm rounded-lg px-3 py-2 focus:outline-none focus:border-[#00a884] transition-colors"
                    onClick={(e) => e.stopPropagation()}
                  />
                </div>
                <div>
                  <p className="text-xs text-[#8696a0] uppercase tracking-wider mb-2">Update Status</p>
                  <div className="flex flex-wrap gap-2">
                    {actions.filter(s => s !== order.status).map(s => (
                      <button key={s}
                        onClick={(e) => { e.stopPropagation(); onUpdate(order.id, s, vendorMsg || undefined); setVendorMsg(''); }}
                        className={`text-xs px-3 py-1.5 rounded-lg border transition-colors capitalize
                          ${s === 'cancelled'
                            ? 'border-red-500/30 text-red-400 hover:bg-red-500/10'
                            : s === 'confirmed'
                              ? 'border-green-500/30 text-green-400 hover:bg-green-500/10 font-semibold'
                              : 'border-[#00a884]/30 text-[#00a884] hover:bg-[#00a884]/10'
                          }`}
                      >
                        {s === 'confirmed' ? '✅ Confirm Order' : s}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        </motion.div>
      )}
    </div>
  );
}
