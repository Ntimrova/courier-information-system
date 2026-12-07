/**
 * Дзеркало прав ролей із backend.
 *
 * Тут воно потрібне лише щоб не показувати кнопки, які все одно не
 * спрацюють. Справжня перевірка завжди відбувається на сервері: сховати
 * кнопку це як прибрати табличку з дверей, а не замкнути їх.
 */

import type { AnyOrderStatus, OrderStatus, UserRole } from '@/types/api';

export const ROLES_SEEING_ALL_ORDERS: UserRole[] = ['ADMIN', 'DISPATCHER'];
export const ROLES_MANAGING_USERS: UserRole[] = ['ADMIN'];
export const ROLES_VIEWING_USERS: UserRole[] = ['ADMIN'];
export const ROLES_CREATING_ORDERS: UserRole[] = ['ADMIN', 'DISPATCHER', 'CUSTOMER'];
export const ROLES_CHANGING_STATUS: UserRole[] = ['ADMIN', 'DISPATCHER'];
export const ROLES_ASSIGNING_COURIER: UserRole[] = ['ADMIN', 'DISPATCHER'];
export const ROLES_SEEING_MAP: UserRole[] = ['ADMIN', 'DISPATCHER'];

/** Статуси, у яких клієнт ще може редагувати своє замовлення. */
const EDITABLE_STATUSES: AnyOrderStatus[] = ['CREATED', 'CONFIRMED', 'WAITING_FOR_COURIER'];

/** Статуси, у яких замовлення ще можна скасувати (до фізичного забору кур'єром). */
const CANCELLABLE_STATUSES: AnyOrderStatus[] = [
  'CREATED',
  'CONFIRMED',
  'WAITING_FOR_COURIER',
  'COURIER_ASSIGNED',
];

/** Статуси доставки, якими керує сам кур'єр. */
export const COURIER_SETTABLE_STATUSES: OrderStatus[] = [
  'PICKED_UP',
  'IN_TRANSIT',
  'DELIVERED',
  'DELIVERY_FAILED',
];

/** Дозволені переходи статусів (дзеркало status_rules.py на backend). */
export const ALLOWED_TRANSITIONS: Record<string, OrderStatus[]> = {
  CREATED: ['CONFIRMED', 'CANCELLED'],
  CONFIRMED: ['WAITING_FOR_COURIER', 'CANCELLED'],
  WAITING_FOR_COURIER: ['CANCELLED'],
  COURIER_ASSIGNED: ['PICKED_UP', 'CANCELLED'],
  PICKED_UP: ['IN_TRANSIT', 'DELIVERY_FAILED'],
  IN_TRANSIT: ['DELIVERED', 'DELIVERY_FAILED'],
  DELIVERY_FAILED: ['WAITING_FOR_COURIER'],
  DELIVERED: [],
  CANCELLED: [],
};

export function canSeeAllOrders(role: UserRole): boolean {
  return ROLES_SEEING_ALL_ORDERS.includes(role);
}

export function canViewUsers(role: UserRole): boolean {
  return ROLES_VIEWING_USERS.includes(role);
}

export function canManageUsers(role: UserRole): boolean {
  return ROLES_MANAGING_USERS.includes(role);
}

export function canCreateOrders(role: UserRole): boolean {
  return ROLES_CREATING_ORDERS.includes(role);
}

export function canSeeMap(role: UserRole): boolean {
  return ROLES_SEEING_MAP.includes(role);
}

export function canAssignCourier(role: UserRole, orderStatus: AnyOrderStatus): boolean {
  return ROLES_ASSIGNING_COURIER.includes(role) && orderStatus === 'WAITING_FOR_COURIER';
}

/**
 * Чи може роль змінювати статус цього конкретного замовлення.
 * Кур'єр - лише якщо замовлення призначене саме йому.
 */
export function canChangeOrderStatus(
  role: UserRole,
  order?: { courier_id: number | null },
  userId?: number,
): boolean {
  if (ROLES_CHANGING_STATUS.includes(role)) return true;
  if (role === 'COURIER' && order && userId != null) {
    return order.courier_id === userId;
  }
  return false;
}

/** Диспетчер і адміністратор мусять указати клієнта у формі замовлення. */
export function mustChooseCustomer(role: UserRole): boolean {
  return role === 'ADMIN' || role === 'DISPATCHER';
}

export function canEditOrder(
  role: UserRole,
  orderStatus: AnyOrderStatus,
  isOwnOrder: boolean,
): boolean {
  if (orderStatus === 'CANCELLED') return false;
  if (role === 'ADMIN' || role === 'DISPATCHER') return true;
  if (role === 'CUSTOMER') {
    return isOwnOrder && EDITABLE_STATUSES.includes(orderStatus);
  }
  return false;
}

export function canCancelOrder(
  role: UserRole,
  orderStatus: AnyOrderStatus,
  isOwnOrder: boolean,
): boolean {
  if (!CANCELLABLE_STATUSES.includes(orderStatus)) return false;
  if (role === 'ADMIN' || role === 'DISPATCHER') return true;
  if (role === 'CUSTOMER') return isOwnOrder && EDITABLE_STATUSES.includes(orderStatus);
  return false;
}

export function nextStatuses(current: AnyOrderStatus): OrderStatus[] {
  return ALLOWED_TRANSITIONS[current] ?? [];
}

/**
 * Статуси, які кур'єру можна обрати на власному замовленні зараз.
 * «Доставлено» сюди не входить: його кур'єр ставить лише через підтвердження
 * підписом або фото (див. canDeliverWithProof).
 */
export function courierNextStatuses(current: AnyOrderStatus): OrderStatus[] {
  return nextStatuses(current).filter(
    (status) => COURIER_SETTABLE_STATUSES.includes(status) && status !== 'DELIVERED',
  );
}

/** Чи показувати кнопку «Підтвердити доставку» (підпис/фото). */
export function canDeliverWithProof(
  role: UserRole,
  order: { status: AnyOrderStatus; courier_id: number | null },
  userId?: number,
): boolean {
  if (order.status !== 'IN_TRANSIT') return false;
  if (role === 'COURIER') return order.courier_id === userId;
  return ROLES_CHANGING_STATUS.includes(role);
}

export const ROLES_SEEING_ANALYTICS: UserRole[] = ['ADMIN', 'DISPATCHER'];
export const ROLES_SEEING_TARIFFS: UserRole[] = ['ADMIN', 'DISPATCHER'];
export const ROLES_SEEING_INVOICES: UserRole[] = ['ADMIN', 'DISPATCHER', 'CUSTOMER'];

/** Чи може користувач оплатити рахунок цього замовлення. */
export function canPayOrder(
  role: UserRole,
  order: { status: AnyOrderStatus; invoice: { status: string } | null; customer_id: number },
  userId?: number,
): boolean {
  if (order.status === 'CANCELLED' || order.invoice?.status !== 'ISSUED') return false;
  if (role === 'ADMIN' || role === 'DISPATCHER') return true;
  return role === 'CUSTOMER' && order.customer_id === userId;
}
