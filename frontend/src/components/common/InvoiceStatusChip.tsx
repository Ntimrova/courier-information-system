/** Позначка стану рахунку. */

import { Chip, type ChipProps } from '@mui/material';

import { INVOICE_STATUS_LABELS } from '@/i18n/uk';
import type { InvoiceStatus } from '@/types/api';

const COLORS: Record<InvoiceStatus, ChipProps['color']> = {
  ISSUED: 'warning',
  PAID: 'success',
  CANCELLED: 'default',
  REFUNDED: 'info',
};

export function InvoiceStatusChip({
  status,
  size = 'small',
}: {
  status: InvoiceStatus;
  size?: 'small' | 'medium';
}) {
  return <Chip label={INVOICE_STATUS_LABELS[status]} color={COLORS[status]} size={size} />;
}
