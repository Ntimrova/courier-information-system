/** Рахунок за доставку у вигляді документа, який можна роздрукувати. */

import ArrowBackIcon from '@mui/icons-material/ArrowBack';
import PrintIcon from '@mui/icons-material/Print';
import {
  Box,
  Button,
  Divider,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableRow,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { Link as RouterLink, useParams } from 'react-router-dom';

import { ordersApi } from '@/api/endpoints';
import { InvoiceStatusChip } from '@/components/common/InvoiceStatusChip';
import { ErrorState, LoadingState } from '@/components/common/StateViews';
import { DELIVERY_TYPE_LABELS, PACKAGE_SIZE_LABELS, PAYMENT_METHOD_LABELS, t } from '@/i18n/uk';
import { formatDate, formatDateTime, formatMoney, formatWeight } from '@/lib/format';

function Meta({ label, value }: { label: string; value: string }) {
  return (
    <Box sx={{ minWidth: 180 }}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body2">{value}</Typography>
    </Box>
  );
}

export function InvoicePage() {
  const { id } = useParams<{ id: string }>();
  const orderId = Number(id);

  const query = useQuery({
    queryKey: ['orders', orderId, 'invoice'],
    queryFn: () => ordersApi.invoice(orderId),
    enabled: Number.isFinite(orderId),
  });

  if (query.isPending) return <LoadingState />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;

  const invoice = query.data;

  return (
    <Box sx={{ maxWidth: 820, mx: 'auto' }}>
      <Stack direction="row" justifyContent="space-between" sx={{ mb: 2 }} className="no-print">
        <Button
          component={RouterLink}
          to={`/orders/${invoice.order_id}`}
          startIcon={<ArrowBackIcon />}
        >
          {t.actionBack}
        </Button>
        <Button variant="contained" startIcon={<PrintIcon />} onClick={() => window.print()}>
          {t.invoicePrint}
        </Button>
      </Stack>

      <Paper variant="outlined" sx={{ p: { xs: 2.5, sm: 4 } }}>
        <Stack
          direction="row"
          justifyContent="space-between"
          alignItems="flex-start"
          flexWrap="wrap"
          gap={2}
        >
          <Box>
            <Typography variant="overline" color="text.secondary">
              {t.appName}
            </Typography>
            <Typography variant="h4">
              {t.invoiceTitle} {invoice.number}
            </Typography>
          </Box>
          <InvoiceStatusChip status={invoice.status} size="medium" />
        </Stack>

        <Divider sx={{ my: 3 }} />

        <Stack direction="row" flexWrap="wrap" gap={3}>
          <Meta label={t.invoiceDate} value={formatDateTime(invoice.created_at)} />
          <Meta label={t.colTrackingNumber} value={invoice.tracking_number} />
          <Meta
            label={t.invoicePayer}
            value={`${invoice.customer_name} (${invoice.customer_email})`}
          />
          {invoice.paid_at ? (
            <Meta label={t.invoicePaidAt} value={formatDateTime(invoice.paid_at)} />
          ) : null}
          {invoice.payment_method ? (
            <Meta
              label={t.fieldPayment}
              value={`${PAYMENT_METHOD_LABELS[invoice.payment_method]}${
                invoice.card_last4 ? ` •••• ${invoice.card_last4}` : ''
              }`}
            />
          ) : null}
          {invoice.transaction_id ? (
            <Meta label={t.invoiceTransaction} value={invoice.transaction_id} />
          ) : null}
        </Stack>

        <Divider sx={{ my: 3 }} />

        <Stack direction="row" flexWrap="wrap" gap={3} sx={{ mb: 3 }}>
          <Meta label={t.fieldPickupAddress} value={invoice.pickup_address} />
          <Meta label={t.fieldDeliveryAddress} value={invoice.delivery_address} />
          <Meta label={t.fieldRecipientName} value={invoice.recipient_name} />
        </Stack>

        <Table size="small">
          <TableHead>
            <TableRow>
              <TableCell>{t.invoiceService}</TableCell>
              <TableCell align="right">{t.colPrice}</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            <TableRow>
              <TableCell>
                {t.invoiceServiceText}: {invoice.package_description},{' '}
                {formatWeight(invoice.package_weight)}, {PACKAGE_SIZE_LABELS[invoice.package_size]},{' '}
                {DELIVERY_TYPE_LABELS[invoice.delivery_type].toLowerCase()}
                {invoice.distance_km != null ? `, ${invoice.distance_km} км` : ''}
                <Typography variant="caption" color="text.secondary" component="div">
                  {t.fieldDesiredDate}: {formatDate(invoice.desired_delivery_date)}
                </Typography>
              </TableCell>
              <TableCell align="right">{formatMoney(invoice.amount)}</TableCell>
            </TableRow>
            <TableRow>
              <TableCell sx={{ fontWeight: 700, fontSize: 16 }}>{t.invoiceTotal}</TableCell>
              <TableCell align="right" sx={{ fontWeight: 700, fontSize: 16 }}>
                {formatMoney(invoice.amount)}
              </TableCell>
            </TableRow>
          </TableBody>
        </Table>

        <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 3 }}>
          {t.invoiceTestNote}
        </Typography>
      </Paper>
    </Box>
  );
}
