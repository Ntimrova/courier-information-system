/** Кольори статусів для карти - ті самі відтінки, що й у темі застосунку. */

import type { AnyOrderStatus } from '@/types/api';

export const STATUS_HEX: Record<AnyOrderStatus, string> = {
  CREATED: '#0277BD',
  CONFIRMED: '#1B5E9B',
  WAITING_FOR_COURIER: '#ED6C02',
  COURIER_ASSIGNED: '#E07A2F',
  PICKED_UP: '#E07A2F',
  IN_TRANSIT: '#E07A2F',
  DELIVERED: '#2E7D32',
  DELIVERY_FAILED: '#C62828',
  CANCELLED: '#C62828',
};
