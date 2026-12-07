/** Виклики REST API. Компоненти не знають про axios і про адреси. */

import { API_V1, apiClient } from '@/api/client';
import type {
  AnalyticsOverview,
  AppNotification,
  AutoAssignResult,
  CourierProfileUpdatePayload,
  CourierSuggestion,
  DeliveryProof,
  DeliveryProofPayload,
  Invoice,
  InvoiceListItem,
  InvoiceStatus,
  NotificationChannel,
  PaymentPayload,
  Quote,
  QuoteRequest,
  Tariff,
  TariffUpdatePayload,
  DashboardSummary,
  LoginPayload,
  Order,
  OrderListItem,
  OrderListQuery,
  OrderPayload,
  OrderStatus,
  OrderStatusHistoryEntry,
  PaginatedResponse,
  ProfileUpdatePayload,
  RegisterPayload,
  RouteResponse,
  TokenResponse,
  TrackingResult,
  User,
  UserCreatePayload,
  UserListQuery,
  UserShort,
  UserUpdatePayload,
} from '@/types/api';

/** Прибирає порожні значення, щоб у URL не було `?search=&role=`. */
function cleanParams(params: Record<string, unknown>): Record<string, unknown> {
  const result: Record<string, unknown> = {};
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null || value === '') continue;
    result[key] = value;
  }
  return result;
}

// --- Авторизація ---

export const authApi = {
  async login(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>(`${API_V1}/auth/login`, payload);
    return data;
  },
  async register(payload: RegisterPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>(`${API_V1}/auth/register`, payload);
    return data;
  },
  async me(): Promise<User> {
    const { data } = await apiClient.get<User>(`${API_V1}/auth/me`);
    return data;
  },
  async logout(): Promise<void> {
    await apiClient.post(`${API_V1}/auth/logout`);
  },
};

// --- Користувачі ---

export const usersApi = {
  async list(query: UserListQuery): Promise<PaginatedResponse<User>> {
    const { data } = await apiClient.get<PaginatedResponse<User>>(`${API_V1}/users`, {
      params: cleanParams({ ...query }),
    });
    return data;
  },
  async get(userId: number): Promise<User> {
    const { data } = await apiClient.get<User>(`${API_V1}/users/${userId}`);
    return data;
  },
  async create(payload: UserCreatePayload): Promise<User> {
    const { data } = await apiClient.post<User>(`${API_V1}/users`, payload);
    return data;
  },
  async update(userId: number, payload: UserUpdatePayload): Promise<User> {
    const { data } = await apiClient.patch<User>(`${API_V1}/users/${userId}`, payload);
    return data;
  },
  async setStatus(userId: number, isActive: boolean): Promise<User> {
    const { data } = await apiClient.patch<User>(`${API_V1}/users/${userId}/status`, {
      is_active: isActive,
    });
    return data;
  },
  async updateProfile(payload: ProfileUpdatePayload): Promise<User> {
    const { data } = await apiClient.patch<User>(`${API_V1}/users/me`, payload);
    return data;
  },
  async customerOptions(): Promise<UserShort[]> {
    const { data } = await apiClient.get<UserShort[]>(`${API_V1}/users/customers`);
    return data;
  },
  async courierOptions(): Promise<UserShort[]> {
    const { data } = await apiClient.get<UserShort[]>(`${API_V1}/users/couriers`);
    return data;
  },
  async updateCourierProfile(payload: CourierProfileUpdatePayload): Promise<User> {
    const { data } = await apiClient.patch<User>(`${API_V1}/users/me/courier-profile`, payload);
    return data;
  },
};

// --- Замовлення ---

export const ordersApi = {
  async list(query: OrderListQuery): Promise<PaginatedResponse<OrderListItem>> {
    const { data } = await apiClient.get<PaginatedResponse<OrderListItem>>(`${API_V1}/orders`, {
      params: cleanParams({ ...query }),
    });
    return data;
  },
  async get(orderId: number): Promise<Order> {
    const { data } = await apiClient.get<Order>(`${API_V1}/orders/${orderId}`);
    return data;
  },
  async create(payload: OrderPayload): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders`, payload);
    return data;
  },
  async update(orderId: number, payload: Partial<OrderPayload>): Promise<Order> {
    const { data } = await apiClient.patch<Order>(`${API_V1}/orders/${orderId}`, payload);
    return data;
  },
  async changeStatus(orderId: number, status: OrderStatus, comment?: string): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders/${orderId}/status`, {
      status,
      comment: comment || null,
    });
    return data;
  },
  async cancel(orderId: number, comment?: string): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders/${orderId}/cancel`, {
      comment: comment || null,
    });
    return data;
  },
  async history(orderId: number): Promise<OrderStatusHistoryEntry[]> {
    const { data } = await apiClient.get<OrderStatusHistoryEntry[]>(
      `${API_V1}/orders/${orderId}/history`,
    );
    return data;
  },
  async assignCourier(orderId: number, courierId: number): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders/${orderId}/assign-courier`, {
      courier_id: courierId,
    });
    return data;
  },
  async route(): Promise<RouteResponse> {
    const { data } = await apiClient.get<RouteResponse>(`${API_V1}/orders/route`);
    return data;
  },
  async map(): Promise<OrderListItem[]> {
    const { data } = await apiClient.get<OrderListItem[]>(`${API_V1}/orders/map`);
    return data;
  },
  async suggestions(orderId: number): Promise<CourierSuggestion[]> {
    const { data } = await apiClient.get<CourierSuggestion[]>(
      `${API_V1}/orders/${orderId}/courier-suggestions`,
    );
    return data;
  },
  async autoAssign(orderId: number): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders/${orderId}/auto-assign`);
    return data;
  },
  async autoAssignAll(): Promise<AutoAssignResult> {
    const { data } = await apiClient.post<AutoAssignResult>(`${API_V1}/orders/auto-assign-all`);
    return data;
  },
  async deliver(orderId: number, payload: DeliveryProofPayload): Promise<Order> {
    const { data } = await apiClient.post<Order>(`${API_V1}/orders/${orderId}/deliver`, payload);
    return data;
  },
  async proof(orderId: number): Promise<DeliveryProof> {
    const { data } = await apiClient.get<DeliveryProof>(`${API_V1}/orders/${orderId}/proof`);
    return data;
  },
  async invoice(orderId: number): Promise<Invoice> {
    const { data } = await apiClient.get<Invoice>(`${API_V1}/orders/${orderId}/invoice`);
    return data;
  },
  async pay(orderId: number, payload: PaymentPayload): Promise<Invoice> {
    const { data } = await apiClient.post<Invoice>(`${API_V1}/orders/${orderId}/payment`, payload);
    return data;
  },
};

// --- Тарифи ---

export const tariffsApi = {
  async get(): Promise<Tariff> {
    const { data } = await apiClient.get<Tariff>(`${API_V1}/tariffs`);
    return data;
  },
  async update(payload: TariffUpdatePayload): Promise<Tariff> {
    const { data } = await apiClient.put<Tariff>(`${API_V1}/tariffs`, payload);
    return data;
  },
  async quote(payload: QuoteRequest): Promise<Quote> {
    const { data } = await apiClient.post<Quote>(`${API_V1}/tariffs/quote`, payload);
    return data;
  },
};

// --- Рахунки ---

export const invoicesApi = {
  async list(
    page: number,
    pageSize: number,
    status?: InvoiceStatus | '',
  ): Promise<PaginatedResponse<InvoiceListItem>> {
    const { data } = await apiClient.get<PaginatedResponse<InvoiceListItem>>(`${API_V1}/invoices`, {
      params: cleanParams({ page, page_size: pageSize, status }),
    });
    return data;
  },
};

// --- Сповіщення ---

export const notificationsApi = {
  async list(
    page: number,
    pageSize: number,
    channel?: NotificationChannel,
    logOnly = false,
  ): Promise<PaginatedResponse<AppNotification>> {
    const { data } = await apiClient.get<PaginatedResponse<AppNotification>>(
      `${API_V1}/notifications`,
      {
        params: cleanParams({ page, page_size: pageSize, channel, log_only: logOnly || undefined }),
      },
    );
    return data;
  },
  async unreadCount(): Promise<number> {
    const { data } = await apiClient.get<{ unread: number }>(
      `${API_V1}/notifications/unread-count`,
    );
    return data.unread;
  },
  async markRead(id: number): Promise<AppNotification> {
    const { data } = await apiClient.post<AppNotification>(`${API_V1}/notifications/${id}/read`);
    return data;
  },
  async readAll(): Promise<void> {
    await apiClient.post(`${API_V1}/notifications/read-all`);
  },
};

// --- Аналітика ---

export const analyticsApi = {
  async overview(dateFrom?: string, dateTo?: string): Promise<AnalyticsOverview> {
    const { data } = await apiClient.get<AnalyticsOverview>(`${API_V1}/analytics/overview`, {
      params: cleanParams({ date_from: dateFrom, date_to: dateTo }),
    });
    return data;
  },
  /** Скачує CSV через авторизований запит і віддає браузеру як файл. */
  async download(kind: 'orders' | 'couriers', dateFrom?: string, dateTo?: string): Promise<void> {
    const response = await apiClient.get<Blob>(`${API_V1}/analytics/export/${kind}`, {
      params: cleanParams({ date_from: dateFrom, date_to: dateTo }),
      responseType: 'blob',
    });
    const disposition = String(response.headers['content-disposition'] ?? '');
    const match = /filename="?([^";]+)"?/.exec(disposition);
    const url = URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.download = match?.[1] ?? `${kind}.csv`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
  },
};

// --- Публічне відстеження ---

export const trackingApi = {
  async track(trackingNumber: string): Promise<TrackingResult> {
    const { data } = await apiClient.get<TrackingResult>(
      `${API_V1}/tracking/${encodeURIComponent(trackingNumber.trim())}`,
    );
    return data;
  },
};

// --- Dashboard ---

export const dashboardApi = {
  async summary(): Promise<DashboardSummary> {
    const { data } = await apiClient.get<DashboardSummary>(`${API_V1}/dashboard/summary`);
    return data;
  },
};
