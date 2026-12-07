/** Список рахунків: персонал бачить усі, клієнт - власні. */

import {
  Box,
  Button,
  MenuItem,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TablePagination,
  TableRow,
  TextField,
} from '@mui/material';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';

import { invoicesApi } from '@/api/endpoints';
import { useAuth } from '@/auth/useAuth';
import { InvoiceStatusChip } from '@/components/common/InvoiceStatusChip';
import { PageHeader } from '@/components/common/PageHeader';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateViews';
import { INVOICE_STATUS_LABELS, PAYMENT_METHOD_LABELS, t } from '@/i18n/uk';
import { formatDateTime, formatMoney } from '@/lib/format';
import { INVOICE_STATUSES, type InvoiceStatus } from '@/types/api';

export function InvoicesPage() {
  const { user } = useAuth();
  const isStaff = user?.role === 'ADMIN' || user?.role === 'DISPATCHER';
  const [page, setPage] = useState(0);
  const [pageSize, setPageSize] = useState(20);
  const [status, setStatus] = useState<InvoiceStatus | ''>('');

  const query = useQuery({
    queryKey: ['invoices', { page, pageSize, status }],
    queryFn: () => invoicesApi.list(page + 1, pageSize, status),
    placeholderData: keepPreviousData,
  });

  return (
    <Box>
      <PageHeader title={t.invoicesTitle} subtitle={t.invoicesSubtitle} />

      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <TextField
          select
          label={t.colPayment}
          value={status}
          onChange={(event) => {
            setStatus(event.target.value as InvoiceStatus | '');
            setPage(0);
          }}
          sx={{ maxWidth: 240 }}
        >
          <MenuItem value="">{t.allInvoiceStatuses}</MenuItem>
          {INVOICE_STATUSES.map((value) => (
            <MenuItem key={value} value={value}>
              {INVOICE_STATUS_LABELS[value]}
            </MenuItem>
          ))}
        </TextField>
      </Paper>

      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : query.isPending ? (
        <LoadingState />
      ) : query.data.items.length === 0 ? (
        <Paper variant="outlined">
          <EmptyState title={t.invoicesEmpty} />
        </Paper>
      ) : (
        <Paper variant="outlined">
          <TableContainer>
            <Table size="small" sx={{ minWidth: 760 }}>
              <TableHead>
                <TableRow>
                  <TableCell>{t.invoiceNumber}</TableCell>
                  <TableCell>{t.colTrackingNumber}</TableCell>
                  {isStaff ? <TableCell>{t.colCustomer}</TableCell> : null}
                  <TableCell align="right">{t.colPrice}</TableCell>
                  <TableCell>{t.colPayment}</TableCell>
                  <TableCell>{t.fieldPayment}</TableCell>
                  <TableCell>{t.colCreatedAt}</TableCell>
                  <TableCell align="right">{t.colActions}</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {query.data.items.map((invoice) => (
                  <TableRow key={invoice.id} hover>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>{invoice.number}</TableCell>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>{invoice.tracking_number}</TableCell>
                    {isStaff ? <TableCell>{invoice.customer_name}</TableCell> : null}
                    <TableCell align="right" sx={{ whiteSpace: 'nowrap' }}>
                      {formatMoney(invoice.amount)}
                    </TableCell>
                    <TableCell>
                      <InvoiceStatusChip status={invoice.status} />
                    </TableCell>
                    <TableCell>
                      {invoice.payment_method ? PAYMENT_METHOD_LABELS[invoice.payment_method] : '-'}
                    </TableCell>
                    <TableCell sx={{ whiteSpace: 'nowrap' }}>
                      {formatDateTime(invoice.created_at)}
                    </TableCell>
                    <TableCell align="right">
                      <Button
                        component={RouterLink}
                        to={`/orders/${invoice.order_id}/invoice`}
                        size="small"
                      >
                        {t.invoiceOpen}
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
          <TablePagination
            component="div"
            count={query.data.meta.total}
            page={page}
            onPageChange={(_, next) => setPage(next)}
            rowsPerPage={pageSize}
            onRowsPerPageChange={(event) => {
              setPageSize(Number(event.target.value));
              setPage(0);
            }}
            rowsPerPageOptions={[10, 20, 50]}
            labelRowsPerPage={t.rowsPerPage}
            labelDisplayedRows={({ from, to, count }) => `${from}-${to} ${t.paginationOf} ${count}`}
          />
        </Paper>
      )}
    </Box>
  );
}
