/** Типи, що дзеркалять схеми backend. */

export const USER_ROLES = ['ADMIN', 'DISPATCHER', 'COURIER', 'CUSTOMER'] as const;
export type UserRole = (typeof USER_ROLES)[number];

/** Статуси замовлення, включно з кур'єрською доставкою (частина 2). */
export const ORDER_STATUSES = [
  'CREATED',
  'CONFIRMED',
  'WAITING_FOR_COURIER',
  'COURIER_ASSIGNED',
  'PICKED_UP',
  'IN_TRANSIT',
  'DELIVERED',
  'DELIVERY_FAILED',
  'CANCELLED',
] as const;
export type OrderStatus = (typeof ORDER_STATUSES)[number];
/** Залишено заради сумісності: тепер це те саме, що й OrderStatus. */
export type AnyOrderStatus = OrderStatus;

export const DELIVERY_TYPES = ['STANDARD', 'EXPRESS'] as const;
export type DeliveryType = (typeof DELIVERY_TYPES)[number];

export const PACKAGE_SIZES = ['SMALL', 'MEDIUM', 'LARGE'] as const;
export type PackageSize = (typeof PACKAGE_SIZES)[number];

export const VEHICLE_TYPES = ['ON_FOOT', 'BIKE', 'MOPED', 'CAR'] as const;
export type VehicleType = (typeof VEHICLE_TYPES)[number];

export interface CourierProfile {
  vehicle_type: VehicleType;
  work_zone: string;
  shift_start: string;
  shift_end: string;
  max_daily_orders: number;
}

export interface User {
  id: number;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  phone: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  courier_profile: CourierProfile | null;
}

export interface UserShort {
  id: number;
  first_name: string;
  last_name: string;
  full_name: string;
  email: string;
  phone: string;
  role: UserRole;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface Order {
  id: number;
  tracking_number: string;
  customer_id: number;
  customer: UserShort | null;
  courier_id: number | null;
  courier: UserShort | null;
  sender_name: string;
  sender_phone: string;
  pickup_address: string;
  pickup_lat: number | null;
  pickup_lng: number | null;
  recipient_name: string;
  recipient_phone: string;
  delivery_address: string;
  delivery_lat: number | null;
  delivery_lng: number | null;
  package_description: string;
  package_weight: string;
  package_size: PackageSize;
  delivery_type: DeliveryType;
  desired_delivery_date: string;
  comment: string | null;
  status: AnyOrderStatus;
  created_at: string;
  updated_at: string;
  cancelled_at: string | null;
  price: string | null;
  distance_km: number | null;
  invoice: InvoiceBrief | null;
}

export interface OrderListItem {
  id: number;
  tracking_number: string;
  customer_id: number;
  customer: UserShort | null;
  courier_id: number | null;
  courier: UserShort | null;
  pickup_address: string;
  pickup_lat: number | null;
  pickup_lng: number | null;
  delivery_address: string;
  delivery_lat: number | null;
  delivery_lng: number | null;
  delivery_type: DeliveryType;
  desired_delivery_date: string;
  status: AnyOrderStatus;
  created_at: string;
  price: string | null;
  payment_status: InvoiceStatus | null;
}

export interface RouteStop {
  order_id: number;
  tracking_number: string;
  stage: 'pickup' | 'delivery';
  address: string;
  recipient_name: string;
  lat: number;
  lng: number;
  status: AnyOrderStatus;
}

export interface RouteResponse {
  stops: RouteStop[];
  total_distance_km: number;
  road_distance_km: number | null;
  duration_min: number | null;
  /** Точки лінії маршруту [lat, lng]. */
  geometry: [number, number][];
  routing_source: 'osrm' | 'straight';
}

export interface TrackingHistoryItem {
  status: AnyOrderStatus;
  status_label: string;
  created_at: string;
  comment: string | null;
}

export interface TrackingResult {
  tracking_number: string;
  status: AnyOrderStatus;
  status_label: string;
  delivery_type: DeliveryType;
  desired_delivery_date: string;
  created_at: string;
  history: TrackingHistoryItem[];
}

export interface OrderStatusHistoryEntry {
  id: number;
  order_id: number;
  previous_status: AnyOrderStatus | null;
  new_status: AnyOrderStatus;
  changed_by_user_id: number | null;
  changed_by: UserShort | null;
  comment: string | null;
  created_at: string;
}

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  meta: PageMeta;
}

export interface OrderCounters {
  total: number;
  created: number;
  confirmed: number;
  waiting_for_courier: number;
  cancelled: number;
  active: number;
}

export interface DashboardSummary {
  role: UserRole;
  scope: 'all' | 'own' | 'assigned' | 'none';
  counters: OrderCounters;
  recent_orders: OrderListItem[];
  total_users: number | null;
  active_users: number | null;
}

export interface ApiErrorDetailItem {
  field?: string;
  message?: string;
  type?: string;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: ApiErrorDetailItem[] | string | null;
  };
}

// --- Запити ---

export interface LoginPayload {
  email: string;
  password: string;
}

export interface RegisterPayload {
  first_name: string;
  last_name: string;
  email: string;
  phone: string;
  password: string;
}

export interface UserCreatePayload extends RegisterPayload {
  role: UserRole;
  is_active: boolean;
}

export interface UserUpdatePayload {
  first_name?: string;
  last_name?: string;
  email?: string;
  phone?: string;
  role?: UserRole;
  password?: string;
}

export interface ProfileUpdatePayload {
  first_name?: string;
  last_name?: string;
  phone?: string;
  password?: string;
}

export interface CourierProfileUpdatePayload {
  vehicle_type?: VehicleType;
  work_zone?: string;
  shift_start?: string;
  shift_end?: string;
  max_daily_orders?: number;
}

export interface OrderPayload {
  sender_name: string;
  sender_phone: string;
  pickup_address: string;
  recipient_name: string;
  recipient_phone: string;
  delivery_address: string;
  package_description: string;
  package_weight: string;
  package_size: PackageSize;
  delivery_type: DeliveryType;
  desired_delivery_date: string;
  comment?: string | null;
  customer_id?: number | null;
}

export interface UserListQuery {
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: 'asc' | 'desc';
  search?: string;
  role?: UserRole | '';
  is_active?: boolean | null;
}

export interface OrderListQuery {
  page: number;
  page_size: number;
  sort_by: string;
  sort_order: 'asc' | 'desc';
  search?: string;
  status?: OrderStatus | '';
  delivery_type?: DeliveryType | '';
  date_from?: string;
  date_to?: string;
}

// --- Частина 3: тарифи, рахунки, сповіщення, підтвердження, аналітика ---

export const INVOICE_STATUSES = ['ISSUED', 'PAID', 'CANCELLED', 'REFUNDED'] as const;
export type InvoiceStatus = (typeof INVOICE_STATUSES)[number];

export const PAYMENT_METHODS = ['CARD', 'CASH'] as const;
export type PaymentMethod = (typeof PAYMENT_METHODS)[number];

export interface InvoiceBrief {
  number: string;
  amount: string;
  status: InvoiceStatus;
  paid_at: string | null;
}

export interface Invoice {
  id: number;
  number: string;
  order_id: number;
  tracking_number: string;
  amount: string;
  currency: string;
  status: InvoiceStatus;
  payment_method: PaymentMethod | null;
  paid_at: string | null;
  transaction_id: string | null;
  card_last4: string | null;
  created_at: string;
  customer_name: string;
  customer_email: string;
  sender_name: string;
  pickup_address: string;
  recipient_name: string;
  delivery_address: string;
  package_description: string;
  package_weight: string;
  package_size: PackageSize;
  delivery_type: DeliveryType;
  distance_km: number | null;
  desired_delivery_date: string;
}

export interface InvoiceListItem {
  id: number;
  number: string;
  order_id: number;
  tracking_number: string;
  amount: string;
  status: InvoiceStatus;
  payment_method: PaymentMethod | null;
  paid_at: string | null;
  created_at: string;
  customer_name: string;
}

export interface PaymentPayload {
  method: PaymentMethod;
  card_number?: string;
  card_holder?: string;
  expiry?: string;
  cvv?: string;
}

export interface Tariff {
  base_fee: string;
  per_kg: string;
  per_km: string;
  size_small_multiplier: string;
  size_medium_multiplier: string;
  size_large_multiplier: string;
  express_multiplier: string;
  min_price: string;
  updated_at: string;
}

export type TariffUpdatePayload = Partial<Omit<Tariff, 'updated_at'>>;

export interface QuoteRequest {
  distance_km?: number;
  package_weight: string;
  package_size: PackageSize;
  delivery_type: DeliveryType;
  pickup_address?: string;
  delivery_address?: string;
}

export interface Quote {
  base_fee: string;
  weight_part: string;
  distance_part: string;
  subtotal: string;
  size_multiplier: string;
  delivery_multiplier: string;
  total: string;
  distance_km: number;
  distance_estimated: boolean;
  currency: string;
}

export type NotificationChannel = 'IN_APP' | 'EMAIL' | 'SMS';

export interface AppNotification {
  id: number;
  order_id: number | null;
  channel: NotificationChannel;
  recipient: string;
  subject: string;
  body: string;
  status: 'SENT' | 'SIMULATED' | 'FAILED';
  is_read: boolean;
  created_at: string;
}

export interface DeliveryProof {
  order_id: number;
  recipient_name: string;
  signature_data: string | null;
  photo_data: string | null;
  note: string | null;
  created_at: string;
}

export interface DeliveryProofPayload {
  recipient_name?: string;
  signature_data?: string | null;
  photo_data?: string | null;
  note?: string;
}

export interface CourierSuggestion {
  courier: UserShort;
  score: number;
  eligible: boolean;
  active_orders: number;
  max_daily_orders: number;
  vehicle_type: VehicleType | null;
  work_zone: string;
  distance_to_pickup_km: number | null;
  reasons: string[];
}

export interface AutoAssignResult {
  assigned: number;
  skipped: number;
  details: string[];
}

export interface AnalyticsKpi {
  total_orders: number;
  active_orders: number;
  delivered: number;
  failed: number;
  cancelled: number;
  success_rate: number | null;
  revenue_billed: string;
  revenue_paid: string;
  average_price: string | null;
  average_delivery_minutes: number | null;
}

export interface AnalyticsCourier {
  courier_id: number;
  courier_name: string;
  assigned_total: number;
  delivered: number;
  failed: number;
  in_progress: number;
  success_rate: number | null;
  average_delivery_minutes: number | null;
  revenue_delivered: string;
}

export interface AnalyticsOverview {
  date_from: string;
  date_to: string;
  kpi: AnalyticsKpi;
  by_day: { date: string; orders: number; revenue: string }[];
  by_hour: { hour: number; orders: number }[];
  by_status: { key: string; count: number }[];
  by_delivery_type: { key: string; count: number }[];
  couriers: AnalyticsCourier[];
}
