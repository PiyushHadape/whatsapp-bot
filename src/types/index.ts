export interface User {
  id: number;
  username: string;
  email: string;
  is_active: boolean;
  created_at: string;
}

export interface Message {
  id: number;
  conversation_id: number;
  sender: 'user' | 'bot';
  message: string;
  intent?: string;
  confidence?: number;
  entities?: Record<string, any>;
  extra_data?: Record<string, any>;
  created_at: string;
}

export interface Conversation {
  id: number;
  user_id: number;
  bot_type: 'gym' | 'restaurant' | 'grocery';
  created_at: string;
  updated_at: string;
  messages: Message[];
  last_message?: Message;
}

export interface ConversationListItem {
  id: number;
  bot_type: 'gym' | 'restaurant' | 'grocery';
  created_at: string;
  updated_at: string;
  last_message?: string;
  last_message_time?: string;
}

export interface Bot {
  id: string;
  name: string;
  emoji: string;
  description: string;
}

export interface QuickReply {
  label: string;
  value: string;
}

export interface BotMessageResponse {
  success: boolean;
  message: string;
  intent?: string;
  confidence?: number;
  entities?: Record<string, any>;
  conversation_id: number;
  message_id: number;
  bot_message_id: number;
  timestamp: string;
  quick_replies: QuickReply[];
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
}

export interface RegisterData {
  username: string;
  email: string;
  password: string;
  confirm_password: string;
}

export interface LoginData {
  username_or_email: string;
  password: string;
}

export interface ApiError {
  detail: string | { field: string; message: string }[];
}
