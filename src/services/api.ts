import type { 
  User, 
  Conversation, 
  ConversationListItem,
  Message,
  Bot, 
  BotMessageResponse,
  RegisterData,
  LoginData 
} from '../types';

const API_BASE = (import.meta as any).env?.VITE_API_BASE_URL || 'http://localhost:8000/api';

class ApiService {
  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<T> {
    const url = `${API_BASE}${endpoint}`;
    
    const config: RequestInit = {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...options.headers,
      },
      credentials: 'include',
    };

    const response = await fetch(url, config);
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'An error occurred' }));
      throw error;
    }

    if (response.status === 204) {
      return {} as T;
    }

    return response.json();
  }

  // Auth endpoints
  async register(data: RegisterData): Promise<User> {
    return this.request<User>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async login(data: LoginData): Promise<{ success: boolean; message: string; user: User }> {
    return this.request('/auth/login', {
      method: 'POST',
      body: JSON.stringify(data),
    });
  }

  async logout(): Promise<{ success: boolean; message: string }> {
    return this.request('/auth/logout', {
      method: 'POST',
    });
  }

  async getCurrentUser(): Promise<User> {
    return this.request<User>('/auth/me');
  }

  async checkAuth(): Promise<{ authenticated: boolean; user_id: number | null }> {
    return this.request('/auth/check');
  }

  // Conversation endpoints
  async getConversations(): Promise<ConversationListItem[]> {
    return this.request<ConversationListItem[]>('/conversations');
  }

  async getConversation(id: number): Promise<Conversation> {
    return this.request<Conversation>(`/conversations/${id}`);
  }

  async createConversation(botType: string, vendorBotId?: number): Promise<Conversation> {
    return this.request<Conversation>('/conversations', {
      method: 'POST',
      body: JSON.stringify({ bot_type: botType, vendor_bot_id: vendorBotId || null }),
    });
  }

  async deleteConversation(id: number): Promise<void> {
    return this.request(`/conversations/${id}`, {
      method: 'DELETE',
    });
  }

  async getMessages(conversationId: number): Promise<Message[]> {
    return this.request<Message[]>(`/conversations/${conversationId}/messages`);
  }

  async getNewMessages(conversationId: number, afterId: number): Promise<Message[]> {
    return this.request<Message[]>(`/conversations/${conversationId}/messages/new?after_id=${afterId}`);
  }

  // Bot endpoints
  async sendBotMessage(
    botType: 'gym' | 'restaurant' | 'grocery',
    message: string,
    conversationId?: number,
    vendorBotId?: number
  ): Promise<BotMessageResponse> {
    return this.request<BotMessageResponse>(`/bots/${botType}/message`, {
      method: 'POST',
      body: JSON.stringify({
        message,
        conversation_id: conversationId,
        vendor_bot_id: vendorBotId || null,
      }),
    });
  }

  async getBotsInfo(): Promise<{ bots: Bot[] }> {
    return this.request<{ bots: Bot[] }>('/bots/info');
  }

  // DM endpoints
  async searchUsers(query: string): Promise<{ id: number; username: string }[]> {
    return this.request(`/dm/users/search?q=${encodeURIComponent(query)}`);
  }

  async getDMConversations(): Promise<any[]> {
    return this.request('/dm/conversations');
  }

  async getOrCreateDM(otherUserId: number): Promise<any> {
    return this.request(`/dm/conversations/${otherUserId}`, { method: 'POST' });
  }

  async getDMMessages(convId: number): Promise<any[]> {
    return this.request(`/dm/conversations/${convId}/messages`);
  }

  async sendDM(convId: number, message: string): Promise<any> {
    return this.request(`/dm/conversations/${convId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ message }),
    });
  }

  async getNewDMMessages(convId: number, afterId: number): Promise<any[]> {
    return this.request(`/dm/conversations/${convId}/messages/new?after_id=${afterId}`);
  }

  async sendHeartbeat(): Promise<void> {
    return this.request('/dm/heartbeat', { method: 'POST' });
  }

  async setTyping(convId: number): Promise<void> {
    return this.request(`/dm/typing/${convId}`, { method: 'POST' });
  }

  async clearTyping(convId: number): Promise<void> {
    return this.request(`/dm/typing/${convId}`, { method: 'DELETE' });
  }

  async getDMStatus(convId: number): Promise<{ online: boolean; typing: boolean; last_seen: string | null; read_message_ids: number[] }> {
    return this.request(`/dm/conversations/${convId}/status`);
  }

  // Vendor management endpoints
  async vendorRegister(data: any): Promise<any> {
    return this.request('/vendors/register', { method: 'POST', body: JSON.stringify(data) });
  }

  async vendorMgmtLogin(email: string, password: string): Promise<any> {
    return this.request('/vendors/login', { method: 'POST', body: JSON.stringify({ email, password }) });
  }

  async vendorMgmtMe(): Promise<any> {
    return this.request('/vendors/me');
  }

  async vendorMgmtLogout(): Promise<any> {
    return this.request('/vendors/logout', { method: 'POST' });
  }

  async vendorCreateBot(data: any): Promise<any> {
    return this.request('/vendors/bots', { method: 'POST', body: JSON.stringify(data) });
  }

  async vendorListBots(): Promise<any[]> {
    return this.request('/vendors/bots');
  }

  async vendorGetBot(botId: number): Promise<any> {
    return this.request(`/vendors/bots/${botId}`);
  }

  async vendorUpdateBot(botId: number, data: any): Promise<any> {
    return this.request(`/vendors/bots/${botId}`, { method: 'PUT', body: JSON.stringify(data) });
  }

  async vendorDeployBot(botId: number): Promise<any> {
    return this.request(`/vendors/bots/${botId}/deploy`, { method: 'POST' });
  }

  async vendorDeactivateBot(botId: number): Promise<any> {
    return this.request(`/vendors/bots/${botId}/deactivate`, { method: 'POST' });
  }

  async vendorAnalytics(): Promise<any> {
    return this.request('/vendors/analytics');
  }

  async vendorTestBot(botId: number, message: string): Promise<any> {
    return this.request(`/vendors/bots/${botId}/test`, { method: 'POST', body: JSON.stringify({ message }) });
  }

  async discoverBots(query: string = '', category: string = ''): Promise<any[]> {
    const params = new URLSearchParams();
    if (query) params.set('q', query);
    if (category) params.set('category', category);
    return this.request(`/vendors/public/bots?${params.toString()}`);
  }

  async getPublicBot(botId: number): Promise<any> {
    return this.request(`/vendors/public/bots/${botId}`);
  }

  // Vendor categories
  async vendorListGroceryCategories(): Promise<any[]> { return this.request('/vendor-data/grocery/categories'); }
  async vendorCreateGroceryCategory(data: any): Promise<any> { return this.request('/vendor-data/grocery/categories', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorDeleteGroceryCategory(id: number): Promise<any> { return this.request(`/vendor-data/grocery/categories/${id}`, { method: 'DELETE' }); }
  async vendorListRestaurantCategories(): Promise<any[]> { return this.request('/vendor-data/restaurant/categories'); }
  async vendorCreateRestaurantCategory(data: any): Promise<any> { return this.request('/vendor-data/restaurant/categories', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorDeleteRestaurantCategory(id: number): Promise<any> { return this.request(`/vendor-data/restaurant/categories/${id}`, { method: 'DELETE' }); }

  // Vendor data CRUD
  async vendorListProducts(): Promise<any[]> { return this.request('/vendor-data/grocery/products'); }
  async vendorCreateProduct(data: any): Promise<any> { return this.request('/vendor-data/grocery/products', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorUpdateProduct(id: number, data: any): Promise<any> { return this.request(`/vendor-data/grocery/products/${id}`, { method: 'PUT', body: JSON.stringify(data) }); }
  async vendorDeleteProduct(id: number): Promise<any> { return this.request(`/vendor-data/grocery/products/${id}`, { method: 'DELETE' }); }
  async vendorBulkCreateProducts(items: any[]): Promise<any> { return this.request('/vendor-data/grocery/products/bulk', { method: 'POST', body: JSON.stringify(items) }); }

  async vendorListMenu(): Promise<any[]> { return this.request('/vendor-data/restaurant/menu'); }
  async vendorCreateMenuItem(data: any): Promise<any> { return this.request('/vendor-data/restaurant/menu', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorUpdateMenuItem(id: number, data: any): Promise<any> { return this.request(`/vendor-data/restaurant/menu/${id}`, { method: 'PUT', body: JSON.stringify(data) }); }
  async vendorDeleteMenuItem(id: number): Promise<any> { return this.request(`/vendor-data/restaurant/menu/${id}`, { method: 'DELETE' }); }
  async vendorBulkCreateMenuItems(items: any[]): Promise<any> { return this.request('/vendor-data/restaurant/menu/bulk', { method: 'POST', body: JSON.stringify(items) }); }

  async vendorListPlans(): Promise<any[]> { return this.request('/vendor-data/gym/plans'); }
  async vendorCreatePlan(data: any): Promise<any> { return this.request('/vendor-data/gym/plans', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorUpdatePlan(id: number, data: any): Promise<any> { return this.request(`/vendor-data/gym/plans/${id}`, { method: 'PUT', body: JSON.stringify(data) }); }
  async vendorDeletePlan(id: number): Promise<any> { return this.request(`/vendor-data/gym/plans/${id}`, { method: 'DELETE' }); }

  async vendorListTrainers(): Promise<any[]> { return this.request('/vendor-data/gym/trainers'); }
  async vendorCreateTrainer(data: any): Promise<any> { return this.request('/vendor-data/gym/trainers', { method: 'POST', body: JSON.stringify(data) }); }
  async vendorUpdateTrainer(id: number, data: any): Promise<any> { return this.request(`/vendor-data/gym/trainers/${id}`, { method: 'PUT', body: JSON.stringify(data) }); }
  async vendorDeleteTrainer(id: number): Promise<any> { return this.request(`/vendor-data/gym/trainers/${id}`, { method: 'DELETE' }); }

  // Legacy vendor endpoints (order management)
  async vendorLogin(username: string, password: string): Promise<any> {
    return this.request('/vendor/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
  }

  async vendorLogout(): Promise<any> {
    return this.request('/vendor/logout', { method: 'POST' });
  }

  async vendorMe(): Promise<any> {
    return this.request('/vendor/me');
  }

  async vendorDashboard(): Promise<any> {
    return this.request('/vendor/dashboard');
  }

  async vendorUpdateOrderStatus(orderId: number, status: string, message?: string): Promise<any> {
    return this.request(`/vendor/orders/${orderId}/status`, {
      method: 'PUT',
      body: JSON.stringify({ status, message: message || null }),
    });
  }
}

export const api = new ApiService();
export default api;
