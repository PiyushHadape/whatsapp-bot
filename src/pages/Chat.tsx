import { useState, useEffect, useRef, useCallback } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
  Search, MoreVertical, Send, Smile, Paperclip, MessageSquarePlus,
  ArrowLeft, CheckCheck, Check, LogOut, User as UserIcon, X, Bot, RefreshCw
} from 'lucide-react';
import VoiceRecorder from '../components/VoiceRecorder';
import ConfirmDialog from '../components/ConfirmDialog';
import { useAuth } from '../context/AuthContext';
import api from '../services/api';
import { showToast } from '../components/Toast';
import type { Message, ConversationListItem, QuickReply } from '../types';

const EMOJI: Record<string, string> = { gym: '🏋️', restaurant: '🍽️', grocery: '🛒' };

type ActiveChat =
  | { type: 'bot'; botId: string; botName: string; botEmoji: string; botCategory: string; vendorBotId?: number }
  | { type: 'dm'; dmConvId: number; otherUserId: number; otherUsername: string };

interface DMConv {
  id: number; other_user_id: number; other_username: string;
  last_message?: string; last_message_time?: string; unread_count: number;
  other_user_online: boolean; other_user_last_seen?: string; other_user_typing: boolean;
}

interface BotSearchResult {
  id: number; bot_name: string; category: string; description: string;
  business_name: string; location: string; profile_photo_url?: string;
}

function formatLastSeen(iso: string | undefined | null): string {
  if (!iso) return 'offline';
  const d = new Date(iso);
  const diffMs = Date.now() - d.getTime();
  if (diffMs < 60000) return 'just now';
  if (diffMs < 3600000) return `${Math.floor(diffMs / 60000)}m ago`;
  if (diffMs < 86400000) return `today at ${d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
  return d.toLocaleDateString([], { month: 'short', day: 'numeric' }) + ' ' + d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}

export default function Chat() {
  const { user, logout } = useAuth();
  const [conversations, setConversations] = useState<ConversationListItem[]>([]);
  const [dmConversations, setDmConversations] = useState<DMConv[]>([]);
  const [activeChat, setActiveChat] = useState<ActiveChat | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [dmMessages, setDmMessages] = useState<any[]>([]);
  const [quickReplies, setQuickReplies] = useState<QuickReply[]>([]);
  const [inputText, setInputText] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [showMenu, setShowMenu] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [userSearchResults, setUserSearchResults] = useState<{ id: number; username: string }[]>([]);
  const [botSearchResults, setBotSearchResults] = useState<BotSearchResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [isMobileView, setIsMobileView] = useState(false);
  const [otherUserOnline, setOtherUserOnline] = useState(false);
  const [otherUserTyping, setOtherUserTyping] = useState(false);
  const [showLogoutConfirm, setShowLogoutConfirm] = useState(false);
  const [otherUserLastSeen, setOtherUserLastSeen] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const lastMessageIdRef = useRef<number>(0);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const searchTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const typingTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const hasConversations = conversations.length > 0 || dmConversations.length > 0;

  useEffect(() => { loadAll(); const h = () => setIsMobileView(window.innerWidth < 768); h(); window.addEventListener('resize', h); return () => window.removeEventListener('resize', h); }, []);
  useEffect(() => { api.sendHeartbeat().catch(() => {}); const hb = setInterval(() => api.sendHeartbeat().catch(() => {}), 10000); return () => clearInterval(hb); }, []);
  useEffect(() => { scrollToBottom(); }, [messages, dmMessages, isTyping, otherUserTyping]);

  // Polling
  useEffect(() => {
    if (pollingRef.current) clearInterval(pollingRef.current);
    pollingRef.current = setInterval(async () => {
      if (!isSending && lastMessageIdRef.current > 0) {
        try {
          if (activeChat?.type === 'bot' && conversationId) {
            const n = await api.getNewMessages(conversationId, lastMessageIdRef.current);
            if (n.length > 0) { setMessages(p => { const ids = new Set(p.map(m => m.id)); const f = n.filter((m: any) => !ids.has(m.id)); return f.length ? [...p, ...f] : p; }); lastMessageIdRef.current = n[n.length - 1].id; }
          } else if (activeChat?.type === 'dm') {
            const n = await api.getNewDMMessages(activeChat.dmConvId, lastMessageIdRef.current);
            if (n.length > 0) { setDmMessages(p => { const ids = new Set(p.map((m: any) => m.id)); const f = n.filter((m: any) => !ids.has(m.id)); return f.length ? [...p, ...f] : p; }); lastMessageIdRef.current = n[n.length - 1].id; }
            const st = await api.getDMStatus(activeChat.dmConvId);
            setOtherUserOnline(st.online); setOtherUserTyping(st.typing); setOtherUserLastSeen(st.last_seen);
            if (st.read_message_ids?.length) { const rs = new Set(st.read_message_ids); setDmMessages(p => p.map((m: any) => rs.has(m.id) && !m.is_read ? { ...m, is_read: true } : m)); }
          }
        } catch {}
      }
      try {
        const [convs, dms] = await Promise.all([api.getConversations(), api.getDMConversations()]);

        // Toast for new bot messages (vendor order confirmations etc.)
        for (const conv of convs) {
          const prev = conversations.find(c => c.id === conv.id);
          const isAct = activeChat?.type === 'bot' && conversationId === conv.id;
          if (prev && prev.last_message !== conv.last_message && conv.last_message && !isAct) {
            const emojiMap: Record<string, string> = { gym: '🏋️', restaurant: '🍽️', grocery: '🛒' };
            const botName = (conv as any).bot_name || conv.bot_type;
            const preview = conv.last_message.length > 60 ? conv.last_message.slice(0, 60) + '...' : conv.last_message;
            showToast(preview, emojiMap[conv.bot_type] || '🤖', 'info', botName);
          }
        }

        // Toast for new DM messages
        for (const dm of dms) {
          const prev = dmConversations.find(d => d.id === dm.id);
          const isAct = activeChat?.type === 'dm' && (activeChat as any).dmConvId === dm.id;
          if (prev && prev.last_message !== dm.last_message && dm.last_message && !isAct && dm.unread_count > 0)
            showToast(dm.last_message.slice(0, 60), '👤', 'info', dm.other_username);
        }
        setConversations(convs); setDmConversations(dms);
      } catch {}
    }, 2000);
    return () => { if (pollingRef.current) clearInterval(pollingRef.current); };
  }, [conversationId, activeChat, isSending, conversations, dmConversations]);

  // Search — searches both users AND vendor bots
  useEffect(() => {
    if (searchTimeoutRef.current) clearTimeout(searchTimeoutRef.current);
    const q = searchQuery.trim();
    if (q.length < 2) { setUserSearchResults([]); setBotSearchResults([]); setIsSearching(false); return; }
    setIsSearching(true);
    searchTimeoutRef.current = setTimeout(async () => {
      try {
        const [users, bots] = await Promise.all([api.searchUsers(q), api.discoverBots(q)]);
        setUserSearchResults(users);
        setBotSearchResults(bots);
      } catch { setUserSearchResults([]); setBotSearchResults([]); }
      setIsSearching(false);
    }, 300);
  }, [searchQuery]);

  const scrollToBottom = () => { messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' }); };
  const loadAll = async () => { try { const [c, d] = await Promise.all([api.getConversations(), api.getDMConversations()]); setConversations(c); setDmConversations(d); } catch {} };

  // ── Select a vendor bot (from search or existing conversation) ──
  const selectVendorBot = async (botId: string, botName: string, category: string, emoji?: string, vendorBotId?: number) => {
    setActiveChat({ type: 'bot', botId, botName, botEmoji: emoji || EMOJI[category] || '🤖', botCategory: category, vendorBotId });
    setMessages([]); setDmMessages([]); setQuickReplies([]);
    setConversationId(null); lastMessageIdRef.current = 0;
    setSearchQuery(''); setUserSearchResults([]); setBotSearchResults([]);
    setOtherUserOnline(false); setOtherUserTyping(false);
    try {
      const conv = await api.createConversation(category, vendorBotId);
      setConversationId(conv.id);
      if (conv.messages?.length) { setMessages(conv.messages); lastMessageIdRef.current = conv.messages[conv.messages.length - 1].id; }
      // Refresh sidebar so the new conversation appears immediately
      loadAll();
    } catch {}
  };

  // ── Select existing bot conversation from sidebar (REUSE existing conversation) ──
  const selectBotConversation = async (conv: ConversationListItem) => {
    const category = conv.bot_type;
    const defaultNames: Record<string, string> = { gym: 'Gym Assistant', restaurant: 'Restaurant Assistant', grocery: 'Grocery Assistant' };
    const name = (conv as any).bot_name || defaultNames[category] || category;
    const vendorBotId = (conv as any).bot_id || undefined;

    // Directly reuse the existing conversation — do NOT create a new one
    setActiveChat({ type: 'bot', botId: category, botName: name, botEmoji: EMOJI[category] || '🤖', botCategory: category, vendorBotId });
    setDmMessages([]); setQuickReplies([]);
    setSearchQuery(''); setUserSearchResults([]); setBotSearchResults([]);
    setOtherUserOnline(false); setOtherUserTyping(false);

    // Set the existing conversation ID directly
    setConversationId(conv.id);
    lastMessageIdRef.current = 0;

    // Load existing messages from this conversation
    try {
      const fullConv = await api.getConversation(conv.id);
      if (fullConv.messages?.length) {
        setMessages(fullConv.messages);
        lastMessageIdRef.current = fullConv.messages[fullConv.messages.length - 1].id;
      } else {
        setMessages([]);
      }
    } catch {
      setMessages([]);
    }
  };

  // ── Start bot from search result ──
  const startBotFromSearch = (bot: BotSearchResult) => {
    selectVendorBot(String(bot.id), bot.bot_name, bot.category, undefined, bot.id);
  };

  // ── Select DM ──
  const selectDM = async (dm: DMConv) => {
    setActiveChat({ type: 'dm', dmConvId: dm.id, otherUserId: dm.other_user_id, otherUsername: dm.other_username });
    setMessages([]); setDmMessages([]); setQuickReplies([]); setConversationId(null); lastMessageIdRef.current = 0;
    setSearchQuery(''); setUserSearchResults([]); setBotSearchResults([]);
    setOtherUserOnline(dm.other_user_online); setOtherUserTyping(false); setOtherUserLastSeen(dm.other_user_last_seen || null);
    try { const msgs = await api.getDMMessages(dm.id); setDmMessages(msgs); if (msgs.length) lastMessageIdRef.current = msgs[msgs.length - 1].id; const st = await api.getDMStatus(dm.id); setOtherUserOnline(st.online); setOtherUserLastSeen(st.last_seen); loadAll(); } catch {}
  };

  const startDMWithUser = async (u: { id: number; username: string }) => {
    setSearchQuery(''); setUserSearchResults([]); setBotSearchResults([]);
    try { const conv = await api.getOrCreateDM(u.id); setActiveChat({ type: 'dm', dmConvId: conv.id, otherUserId: u.id, otherUsername: u.username }); setMessages([]); setQuickReplies([]); lastMessageIdRef.current = 0; setOtherUserOnline(conv.other_user_online); setOtherUserLastSeen(conv.other_user_last_seen || null); const msgs = await api.getDMMessages(conv.id); setDmMessages(msgs); if (msgs.length) lastMessageIdRef.current = msgs[msgs.length - 1].id; } catch {}
  };

  const handleInputChange = (v: string) => {
    setInputText(v);
    if (activeChat?.type === 'dm' && v.trim()) { api.setTyping(activeChat.dmConvId).catch(() => {}); if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current); typingTimeoutRef.current = setTimeout(() => { if (activeChat?.type === 'dm') api.clearTyping(activeChat.dmConvId).catch(() => {}); }, 3000); }
  };

  const sendBotMessage = useCallback(async (text: string) => {
    if (!text.trim() || activeChat?.type !== 'bot' || isSending) return;
    const userMsg: Message = { id: Date.now(), conversation_id: conversationId || 0, sender: 'user', message: text, created_at: new Date().toISOString() };
    setMessages(p => [...p, userMsg]); setInputText(''); setIsSending(true); setQuickReplies([]); setIsTyping(true);
    try {
      const res = await api.sendBotMessage(activeChat.botCategory as any, text, conversationId || undefined, activeChat.vendorBotId);
      if (!conversationId) setConversationId(res.conversation_id);
      const botMsg: Message = { id: res.bot_message_id, conversation_id: res.conversation_id, sender: 'bot', message: res.message, intent: res.intent, created_at: res.timestamp };
      await new Promise(r => setTimeout(r, 1000 + Math.random() * 1000));
      setIsTyping(false);
      setMessages(p => [...p.map(m => m.id === userMsg.id ? { ...m, id: res.message_id } : m), botMsg]);
      lastMessageIdRef.current = res.bot_message_id;
      setTimeout(() => setQuickReplies(res.quick_replies || []), 300);
      loadAll();
    } catch { setIsTyping(false); setMessages(p => [...p, { id: Date.now(), conversation_id: 0, sender: 'bot', message: 'Sorry, an error occurred.', created_at: new Date().toISOString() }]); }
    finally { setIsSending(false); }
  }, [activeChat, conversationId, isSending]);

  const sendDMMessage = useCallback(async (text: string) => {
    if (!text.trim() || activeChat?.type !== 'dm' || isSending) return;
    setInputText(''); setIsSending(true); api.clearTyping(activeChat.dmConvId).catch(() => {});
    try { const msg = await api.sendDM(activeChat.dmConvId, text); setDmMessages(p => [...p, msg]); lastMessageIdRef.current = msg.id; loadAll(); }
    catch { showToast('Could not send message.', '❌', 'warning', 'Error'); }
    finally { setIsSending(false); }
  }, [activeChat, isSending]);

  const handleSend = (e: React.FormEvent) => { e.preventDefault(); if (!inputText.trim()) return; if (activeChat?.type === 'bot') sendBotMessage(inputText); else if (activeChat?.type === 'dm') sendDMMessage(inputText); };
  const formatTime = (iso: string) => new Date(iso).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  const handleLogout = async () => { try { await logout(); } catch {} };

  const showSearchDropdown = searchQuery.trim().length >= 2;
  const showSidebar = !isMobileView || !activeChat;
  const showChatArea = !isMobileView || !!activeChat;
  const isBot = activeChat?.type === 'bot';
  const isDM = activeChat?.type === 'dm';
  const chatTitle = isBot ? (activeChat as any).botName : isDM ? (activeChat as any).otherUsername : '';
  const chatEmoji = isBot ? (activeChat as any).botEmoji : null;
  const getStatusLine = () => { if (isBot) return isTyping ? 'typing...' : 'online'; if (isDM) { if (otherUserTyping) return 'typing...'; if (otherUserOnline) return 'online'; return `last seen ${formatLastSeen(otherUserLastSeen)}`; } return ''; };
  const currentMessages = isBot ? messages : dmMessages;

  return (
    <div className="flex h-screen bg-[#111b21] overflow-hidden">
      {/* SIDEBAR */}
      <AnimatePresence>
        {showSidebar && (
          <motion.div initial={isMobileView ? { x: -320 } : false} animate={{ x: 0 }} exit={{ x: -320 }}
            className="w-full md:w-[400px] flex flex-col border-r border-[#222d34] bg-[#111b21]">

            {/* Header */}
            <div className="h-14 flex items-center justify-between px-4 bg-[#202c33]">
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-full bg-[#6b7c85] flex items-center justify-center"><UserIcon className="w-6 h-6 text-[#cfd8dc]" /></div>
                <span className="text-[#e9edef] font-medium">{user?.username}</span>
              </div>
              <div className="relative">
                <button onClick={() => setShowMenu(!showMenu)} className="p-2 text-[#aebac1] hover:bg-[#374248] rounded-full transition-colors"><MoreVertical className="w-5 h-5" /></button>
                {showMenu && (<div className="absolute right-0 top-full mt-1 bg-[#233138] rounded-md shadow-xl py-2 min-w-[160px] z-50"><button onClick={() => { setShowMenu(false); setShowLogoutConfirm(true); }} className="w-full px-4 py-2 text-left text-[#d1d7db] hover:bg-[#182229] flex items-center gap-3"><LogOut className="w-4 h-4" /> Logout</button></div>)}
              </div>
            </div>

            {/* Search */}
            <div className="p-2 bg-[#111b21] relative">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-[#8696a0]" />
                <input type="text" placeholder="Search bots or users..." value={searchQuery} onChange={e => setSearchQuery(e.target.value)}
                  className="w-full bg-[#202c33] text-[#d1d7db] placeholder-[#8696a0] text-sm rounded-lg pl-10 pr-8 py-2 focus:outline-none" />
                {searchQuery && <button onClick={() => { setSearchQuery(''); setUserSearchResults([]); setBotSearchResults([]); }} className="absolute right-3 top-1/2 -translate-y-1/2 text-[#8696a0] hover:text-[#d1d7db]"><X className="w-4 h-4" /></button>}
              </div>

              {showSearchDropdown && (
                <div className="absolute left-2 right-2 top-full mt-1 bg-[#233138] rounded-lg shadow-2xl z-50 max-h-72 overflow-y-auto border border-[#3b4a54]">
                  {isSearching && <p className="p-3 text-[#8696a0] text-sm">Searching...</p>}

                  {/* Bot results */}
                  {botSearchResults.length > 0 && (
                    <>
                      <p className="px-4 pt-3 pb-1 text-[#00a884] text-xs font-semibold uppercase tracking-wider">AI Bots</p>
                      {botSearchResults.map(b => (
                        <button key={`bot-${b.id}`} onClick={() => startBotFromSearch(b)}
                          className="w-full flex items-center gap-3 px-4 py-3 hover:bg-[#2a3942] transition-colors text-left">
                          <div className="w-10 h-10 rounded-full bg-[#00a884] flex items-center justify-center text-lg flex-shrink-0">{EMOJI[b.category] || '🤖'}</div>
                          <div className="flex-1 min-w-0">
                            <p className="text-[#e9edef] text-sm font-medium truncate">{b.bot_name}</p>
                            <p className="text-[#8696a0] text-xs truncate">{b.business_name} • {b.category} {b.location ? `• 📍 ${b.location}` : ''}</p>
                          </div>
                        </button>
                      ))}
                    </>
                  )}

                  {/* User results */}
                  {userSearchResults.length > 0 && (
                    <>
                      <p className="px-4 pt-3 pb-1 text-[#00a884] text-xs font-semibold uppercase tracking-wider">Users</p>
                      {userSearchResults.map(u => (
                        <button key={`user-${u.id}`} onClick={() => startDMWithUser(u)}
                          className="w-full flex items-center gap-3 px-4 py-3 hover:bg-[#2a3942] transition-colors text-left">
                          <div className="w-10 h-10 rounded-full bg-[#6b7c85] flex items-center justify-center flex-shrink-0"><UserIcon className="w-5 h-5 text-[#cfd8dc]" /></div>
                          <div><p className="text-[#e9edef] text-sm font-medium">{u.username}</p><p className="text-[#8696a0] text-xs">Tap to chat</p></div>
                        </button>
                      ))}
                    </>
                  )}

                  {!isSearching && botSearchResults.length === 0 && userSearchResults.length === 0 && (
                    <p className="p-4 text-[#8696a0] text-sm text-center">No bots or users found for "{searchQuery}"</p>
                  )}
                </div>
              )}
            </div>

            {/* Conversation list */}
            <div className="flex-1 overflow-y-auto">
              {!hasConversations && !showSearchDropdown && (
                <div className="flex flex-col items-center justify-center h-full px-8 text-center">
                  <div className="w-16 h-16 bg-[#202c33] rounded-full flex items-center justify-center mb-4 border-2 border-dashed border-[#3b4a54]">
                    <MessageSquarePlus className="w-7 h-7 text-[#8696a0]" />
                  </div>
                  <h3 className="text-[#e9edef] font-medium mb-2">Start a new chat</h3>
                  <p className="text-[#8696a0] text-sm mb-4">Search for AI bots or users to begin a conversation</p>
                  <button onClick={() => document.querySelector<HTMLInputElement>('input[placeholder*="Search"]')?.focus()}
                    className="px-5 py-2.5 bg-[#00a884] hover:bg-[#06cf9c] text-white text-sm font-medium rounded-xl transition-colors">
                    Start New Chat
                  </button>
                </div>
              )}

              {/* DM conversations */}
              {dmConversations.length > 0 && (
                <>
                  <div className="px-4 py-2"><span className="text-[#00a884] text-xs font-medium uppercase tracking-wide">Messages</span></div>
                  {dmConversations.map(dm => {
                    const isAct = isDM && (activeChat as any).dmConvId === dm.id;
                    return (
                      <div key={`dm-${dm.id}`} onClick={() => selectDM(dm)} className={`flex items-center gap-3 px-4 py-3 cursor-pointer transition-colors ${isAct ? 'bg-[#2a3942]' : 'hover:bg-[#202c33]'}`}>
                        <div className="relative flex-shrink-0">
                          <div className="w-12 h-12 rounded-full bg-[#6b7c85] flex items-center justify-center"><UserIcon className="w-6 h-6 text-[#cfd8dc]" /></div>
                          {dm.other_user_online && <div className="absolute bottom-0 right-0 w-3 h-3 bg-[#25D366] rounded-full border-2 border-[#111b21]" />}
                          {dm.unread_count > 0 && <div className="absolute -top-0.5 -right-0.5 min-w-5 h-5 bg-[#25D366] rounded-full flex items-center justify-center px-1"><span className="text-[10px] font-bold text-white">{dm.unread_count}</span></div>}
                        </div>
                        <div className="flex-1 min-w-0 border-b border-[#222d34] pb-3">
                          <div className="flex justify-between items-baseline">
                            <h3 className={`font-medium truncate ${dm.unread_count > 0 ? 'text-white' : 'text-[#e9edef]'}`}>{dm.other_username}</h3>
                            {dm.last_message_time && <span className={`text-xs flex-shrink-0 ml-2 ${dm.unread_count > 0 ? 'text-[#25D366]' : 'text-[#8696a0]'}`}>{formatTime(dm.last_message_time)}</span>}
                          </div>
                          <p className={`text-sm truncate ${dm.unread_count > 0 ? 'text-[#d1d7db] font-medium' : 'text-[#8696a0]'}`}>
                            {dm.other_user_typing ? <span className="text-[#25D366] italic">typing...</span> : (dm.last_message || 'Start chatting')}
                          </p>
                        </div>
                      </div>
                    );
                  })}
                </>
              )}

              {/* Bot conversations (from existing conversation history) */}
              {conversations.length > 0 && (
                <>
                  <div className="px-4 py-2"><span className="text-[#00a884] text-xs font-medium uppercase tracking-wide">AI Bots</span></div>
                  {conversations.map(conv => {
                    const emoji = EMOJI[conv.bot_type] || '🤖';
                    const defaultNames: Record<string, string> = { gym: 'Gym Assistant', restaurant: 'Restaurant Assistant', grocery: 'Grocery Assistant' };
                    const displayName = (conv as any).bot_name || defaultNames[conv.bot_type] || conv.bot_type;
                    const isAct = isBot && conversationId === conv.id;
                    return (
                      <div key={`conv-${conv.id}`} onClick={() => selectBotConversation(conv)} className={`flex items-center gap-3 px-4 py-3 cursor-pointer transition-colors ${isAct ? 'bg-[#2a3942]' : 'hover:bg-[#202c33]'}`}>
                        <div className="w-12 h-12 rounded-full bg-[#00a884] flex items-center justify-center text-2xl flex-shrink-0">{emoji}</div>
                        <div className="flex-1 min-w-0 border-b border-[#222d34] pb-3">
                          <div className="flex justify-between items-baseline">
                            <h3 className="text-[#e9edef] font-medium truncate">{displayName}</h3>
                            {conv.last_message_time && <span className="text-xs text-[#8696a0] flex-shrink-0 ml-2">{formatTime(conv.last_message_time)}</span>}
                          </div>
                          <p className="text-[#8696a0] text-sm truncate">{conv.last_message || 'Tap to chat'}</p>
                        </div>
                      </div>
                    );
                  })}
                </>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* CHAT AREA */}
      <AnimatePresence>
        {showChatArea && (
          <motion.div initial={isMobileView ? { x: 320 } : false} animate={{ x: 0 }} exit={{ x: 320 }} className="flex-1 flex flex-col bg-[#0b141a]">
            {activeChat ? (
              <>
                {/* Header */}
                <div className="h-14 flex items-center px-4 bg-[#202c33]">
                  <div className="flex items-center gap-3 flex-1">
                    {isMobileView && <button onClick={() => setActiveChat(null)} className="p-1 text-[#aebac1] hover:bg-[#374248] rounded-full mr-1"><ArrowLeft className="w-5 h-5" /></button>}
                    {chatEmoji
                      ? <div className="w-10 h-10 rounded-full bg-[#00a884] flex items-center justify-center text-xl">{chatEmoji}</div>
                      : <div className="relative"><div className="w-10 h-10 rounded-full bg-[#6b7c85] flex items-center justify-center"><UserIcon className="w-5 h-5 text-[#cfd8dc]" /></div>{isDM && otherUserOnline && <div className="absolute bottom-0 right-0 w-3 h-3 bg-[#25D366] rounded-full border-2 border-[#202c33]" />}</div>}
                    <div>
                      <h2 className="text-[#e9edef] font-medium">{chatTitle}</h2>
                      <p className={`text-xs ${(isBot ? isTyping : otherUserTyping) ? 'text-[#25D366]' : 'text-[#8696a0]'}`}>{getStatusLine()}</p>
                    </div>
                  </div>
                  {isBot && (
                    <button onClick={() => {
                      // Start new conversation — clear messages but keep the bot selected
                      setMessages([]); setQuickReplies([]); setConversationId(null);
                      lastMessageIdRef.current = 0;
                      showToast('New conversation started', '💬', 'info');
                    }}
                      className="p-2 text-[#8696a0] hover:text-[#e9edef] hover:bg-[#374248] rounded-full transition-colors" title="New conversation">
                      <RefreshCw className="w-5 h-5" />
                    </button>
                  )}
                </div>

                {/* Messages */}
                <div className="flex-1 overflow-y-auto p-4 space-y-2" style={{ backgroundColor: '#0b141a' }}>
                  {currentMessages.length === 0 && !isTyping && (
                    <div className="flex items-center justify-center h-full"><div className="text-center bg-[#202c33] px-6 py-4 rounded-lg"><p className="text-[#8696a0] text-sm">{isBot ? `👋 Say hi to ${chatTitle}!` : `💬 Start chatting with ${chatTitle}`}</p></div></div>
                  )}
                  {isBot && messages.map(msg => (
                    <motion.div key={msg.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}>
                      <div className={`max-w-[85%] md:max-w-[65%] px-3 py-2 rounded-lg ${msg.sender === 'user' ? 'bg-[#005c4b] text-[#e9edef]' : 'bg-[#202c33] text-[#e9edef]'}`} style={{ borderTopRightRadius: msg.sender === 'user' ? 0 : undefined, borderTopLeftRadius: msg.sender === 'bot' ? 0 : undefined }}>
                        <p className="text-sm whitespace-pre-wrap">{msg.message}</p>
                        <div className="flex items-center justify-end gap-1 mt-1"><span className="text-[10px] text-[#8696a0]">{formatTime(msg.created_at)}</span>{msg.sender === 'user' && <CheckCheck className="w-4 h-4 text-[#53bdeb]" />}</div>
                      </div>
                    </motion.div>
                  ))}
                  {isDM && dmMessages.map((msg: any) => { const isMe = msg.sender_id === user?.id; return (
                    <motion.div key={msg.id} initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className={`flex ${isMe ? 'justify-end' : 'justify-start'}`}>
                      <div className={`max-w-[85%] md:max-w-[65%] px-3 py-2 rounded-lg ${isMe ? 'bg-[#005c4b] text-[#e9edef]' : 'bg-[#202c33] text-[#e9edef]'}`} style={{ borderTopRightRadius: isMe ? 0 : undefined, borderTopLeftRadius: !isMe ? 0 : undefined }}>
                        <p className="text-sm whitespace-pre-wrap">{msg.message}</p>
                        <div className="flex items-center justify-end gap-1 mt-1"><span className="text-[10px] text-[#8696a0]">{formatTime(msg.created_at)}</span>{isMe && (msg.is_read ? <CheckCheck className="w-4 h-4 text-[#53bdeb]" /> : <Check className="w-4 h-4 text-[#8696a0]" />)}</div>
                      </div>
                    </motion.div>
                  ); })}
                  {(isTyping || (isDM && otherUserTyping)) && (
                    <div className="flex justify-start"><div className="bg-[#202c33] px-4 py-3 rounded-lg rounded-tl-none"><div className="flex gap-1.5 items-center"><span className="w-2 h-2 bg-[#8696a0] rounded-full animate-bounce" style={{ animationDelay: '0ms', animationDuration: '0.6s' }} /><span className="w-2 h-2 bg-[#8696a0] rounded-full animate-bounce" style={{ animationDelay: '150ms', animationDuration: '0.6s' }} /><span className="w-2 h-2 bg-[#8696a0] rounded-full animate-bounce" style={{ animationDelay: '300ms', animationDuration: '0.6s' }} /></div></div></div>
                  )}
                  {isBot && quickReplies.length > 0 && !isTyping && (
                    <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} className="flex flex-wrap gap-2 pl-1 pt-1">
                      {quickReplies.map((qr, i) => (<button key={i} onClick={() => sendBotMessage(qr.value)} disabled={isSending} className="px-4 py-2 text-sm font-medium text-[#00a884] bg-transparent border border-[#00a884] rounded-full hover:bg-[#00a884]/10 transition-colors disabled:opacity-50">{qr.label}</button>))}
                    </motion.div>
                  )}
                  <div ref={messagesEndRef} />
                </div>

                {/* Input */}
                <div className="px-4 py-3 bg-[#202c33]">
                  <form onSubmit={handleSend} className="flex items-center gap-1">
                    <button type="button" className="p-2 text-[#8696a0] hover:text-[#d1d7db] transition-colors"><Smile className="w-6 h-6" /></button>
                    <button type="button" className="p-2 text-[#8696a0] hover:text-[#d1d7db] transition-colors"><Paperclip className="w-6 h-6" /></button>
                    <input type="text" value={inputText} onChange={e => handleInputChange(e.target.value)} placeholder="Type a message" className="flex-1 bg-[#2a3942] text-[#d1d7db] placeholder-[#8696a0] rounded-lg px-4 py-2.5 focus:outline-none" />
                    {inputText.trim() ? (
                      <button type="submit" disabled={isSending} className="p-2 text-[#8696a0] hover:text-[#00a884] disabled:opacity-50 transition-colors"><Send className="w-6 h-6" /></button>
                    ) : (
                      <VoiceRecorder onTranscript={(text) => setInputText(text)} />
                    )}
                  </form>
                </div>
              </>
            ) : (
              <div className="flex-1 flex flex-col items-center justify-center bg-[#222e35]">
                <div className="w-80 text-center">
                  <Bot className="w-20 h-20 mx-auto mb-6 text-[#8696a0] opacity-40" />
                  <h1 className="text-xl text-[#e9edef] mb-2">Welcome to WhatsApp AI</h1>
                  <p className="text-[#8696a0] text-sm mb-2">Search for AI bots by name or category to start chatting.</p>
                  <p className="text-[#667781] text-xs">You can also search for users to send direct messages.</p>
                </div>
              </div>
            )}
          </motion.div>
        )}
      </AnimatePresence>

      <ConfirmDialog
        open={showLogoutConfirm}
        title="Logout"
        message="Are you sure you want to logout? You'll need to sign in again."
        confirmLabel="Logout"
        cancelLabel="Stay"
        danger
        onConfirm={() => { setShowLogoutConfirm(false); handleLogout(); }}
        onCancel={() => setShowLogoutConfirm(false)}
      />
    </div>
  );
}
