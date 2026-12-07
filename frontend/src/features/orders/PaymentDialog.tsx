/** Оплата рахунку: тестова картка або (для персоналу) готівка. */

import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  ToggleButton,
  ToggleButtonGroup,
  Typography,
} from '@mui/material';
import { useEffect, useState } from 'react';

import { PAYMENT_METHOD_LABELS, t } from '@/i18n/uk';
import { formatMoney } from '@/lib/format';
import type { PaymentMethod, PaymentPayload } from '@/types/api';

function formatCardNumber(value: string): string {
  return value
    .replace(/\D/g, '')
    .slice(0, 19)
    .replace(/(.{4})/g, '$1 ')
    .trim();
}

function formatExpiry(value: string): string {
  const digits = value.replace(/\D/g, '').slice(0, 4);
  return digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits;
}

export function PaymentDialog({
  open,
  amount,
  canTakeCash,
  busy = false,
  error,
  onPay,
  onClose,
}: {
  open: boolean;
  amount: string;
  canTakeCash: boolean;
  busy?: boolean;
  error?: string | null;
  onPay: (payload: PaymentPayload) => void;
  onClose: () => void;
}) {
  const [method, setMethod] = useState<PaymentMethod>('CARD');
  const [number, setNumber] = useState('');
  const [holder, setHolder] = useState('');
  const [expiry, setExpiry] = useState('');
  const [cvv, setCvv] = useState('');

  useEffect(() => {
    if (!open) return;
    setMethod('CARD');
    setNumber('');
    setHolder('');
    setExpiry('');
    setCvv('');
  }, [open]);

  const cardReady =
    number.replace(/\s/g, '').length >= 13 &&
    holder.trim() &&
    expiry.length === 5 &&
    cvv.length >= 3;
  const canSubmit = method === 'CASH' ? true : Boolean(cardReady);

  const submit = () => {
    if (method === 'CASH') {
      onPay({ method: 'CASH' });
      return;
    }
    onPay({
      method: 'CARD',
      card_number: number.replace(/\s/g, ''),
      card_holder: holder.trim(),
      expiry,
      cvv,
    });
  };

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullWidth maxWidth="xs">
      <DialogTitle>{t.payTitle}</DialogTitle>
      <DialogContent>
        <Stack spacing={2} sx={{ pt: 1 }}>
          <Stack direction="row" justifyContent="space-between" alignItems="baseline">
            <Typography color="text.secondary">{t.payAmount}</Typography>
            <Typography variant="h5" color="primary">
              {formatMoney(amount)}
            </Typography>
          </Stack>

          {canTakeCash ? (
            <ToggleButtonGroup
              exclusive
              fullWidth
              size="small"
              value={method}
              onChange={(_, value: PaymentMethod | null) => value && setMethod(value)}
            >
              <ToggleButton value="CARD">{PAYMENT_METHOD_LABELS.CARD}</ToggleButton>
              <ToggleButton value="CASH">{PAYMENT_METHOD_LABELS.CASH}</ToggleButton>
            </ToggleButtonGroup>
          ) : null}

          {error ? <Alert severity="error">{error}</Alert> : null}

          {method === 'CARD' ? (
            <>
              <Alert severity="info" icon={false} sx={{ fontSize: 13 }}>
                {t.payTestHint}
              </Alert>
              <TextField
                label={t.payCardNumber}
                value={number}
                onChange={(event) => setNumber(formatCardNumber(event.target.value))}
                placeholder="4242 4242 4242 4242"
                slotProps={{ htmlInput: { inputMode: 'numeric', autoComplete: 'off' } }}
              />
              <TextField
                label={t.payCardHolder}
                value={holder}
                onChange={(event) => setHolder(event.target.value.toUpperCase())}
                slotProps={{ htmlInput: { autoComplete: 'off' } }}
              />
              <Stack direction="row" spacing={2}>
                <TextField
                  label={t.payExpiry}
                  value={expiry}
                  onChange={(event) => setExpiry(formatExpiry(event.target.value))}
                  placeholder="12/30"
                  slotProps={{ htmlInput: { inputMode: 'numeric', autoComplete: 'off' } }}
                />
                <TextField
                  label={t.payCvv}
                  value={cvv}
                  onChange={(event) => setCvv(event.target.value.replace(/\D/g, '').slice(0, 4))}
                  type="password"
                  slotProps={{ htmlInput: { inputMode: 'numeric', autoComplete: 'off' } }}
                />
              </Stack>
            </>
          ) : (
            <Alert severity="info" icon={false}>
              {t.payCashConfirm}
            </Alert>
          )}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          {t.actionCancel}
        </Button>
        <Button variant="contained" disabled={!canSubmit || busy} onClick={submit}>
          {method === 'CASH' ? t.payCash : t.paySubmit}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
