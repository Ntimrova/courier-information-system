/** Живий розрахунок вартості під час заповнення форми замовлення. */

import CalculateIcon from '@mui/icons-material/Calculate';
import { Alert, Box, Divider, Paper, Skeleton, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useWatch, type Control } from 'react-hook-form';

import { tariffsApi } from '@/api/endpoints';
import type { OrderFormValues } from '@/features/orders/orderSchema';
import { t } from '@/i18n/uk';
import { formatMoney } from '@/lib/format';
import { useDebouncedValue } from '@/lib/useDebouncedValue';

function Row({ label, value }: { label: string; value: string }) {
  return (
    <Stack direction="row" justifyContent="space-between">
      <Typography variant="body2" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="body2">{value}</Typography>
    </Stack>
  );
}

export function QuoteCard({ control }: { control: Control<OrderFormValues> }) {
  const [weight, size, deliveryType, pickup, delivery] = useWatch({
    control,
    name: ['package_weight', 'package_size', 'delivery_type', 'pickup_address', 'delivery_address'],
  });

  const request = useDebouncedValue(
    {
      weight: String(weight ?? '')
        .replace(',', '.')
        .trim(),
      size,
      deliveryType,
      pickup: (pickup ?? '').trim(),
      delivery: (delivery ?? '').trim(),
    },
    900,
  );

  const numericWeight = Number(request.weight);
  const ready = request.weight !== '' && numericWeight > 0 && numericWeight <= 1000;
  const withAddresses = request.pickup.length >= 5 && request.delivery.length >= 5;

  const query = useQuery({
    queryKey: ['quote', request],
    queryFn: () =>
      tariffsApi.quote({
        package_weight: request.weight,
        package_size: request.size,
        delivery_type: request.deliveryType,
        pickup_address: withAddresses ? request.pickup : undefined,
        delivery_address: withAddresses ? request.delivery : undefined,
      }),
    enabled: ready,
    staleTime: 60_000,
    retry: false,
  });

  const quote = query.data;

  return (
    <Paper
      variant="outlined"
      sx={{
        p: 2.5,
        borderColor: 'primary.light',
        backgroundImage: 'linear-gradient(135deg, rgba(27,94,155,0.06), rgba(224,122,47,0.06))',
      }}
    >
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
        <CalculateIcon color="primary" />
        <Typography variant="subtitle1">{t.quoteTitle}</Typography>
      </Stack>
      <Divider sx={{ mb: 2 }} />

      {!ready ? (
        <Typography variant="body2" color="text.secondary">
          {t.quoteHint}
        </Typography>
      ) : query.isPending || !quote ? (
        <Box>
          <Skeleton width="60%" />
          <Skeleton width="40%" />
          <Skeleton width="50%" height={36} />
        </Box>
      ) : (
        <Stack spacing={0.75}>
          <Row label={t.quoteBase} value={formatMoney(quote.base_fee)} />
          <Row label={t.quoteWeight} value={formatMoney(quote.weight_part)} />
          <Row
            label={`${t.quoteDistance} (${quote.distance_km.toLocaleString('uk-UA')} км)`}
            value={formatMoney(quote.distance_part)}
          />
          <Row label={t.quoteSize} value={`× ${Number(quote.size_multiplier).toFixed(2)}`} />
          <Row
            label={t.quoteDelivery}
            value={`× ${Number(quote.delivery_multiplier).toFixed(2)}`}
          />
          <Divider sx={{ my: 1 }} />
          <Stack direction="row" justifyContent="space-between" alignItems="baseline">
            <Typography fontWeight={600}>{t.quoteTotal}</Typography>
            <Typography variant="h5" color="primary">
              {formatMoney(quote.total)}
            </Typography>
          </Stack>
          {quote.distance_estimated ? (
            <Alert severity="info" icon={false} sx={{ mt: 1, py: 0 }}>
              {t.quoteEstimated}
            </Alert>
          ) : null}
        </Stack>
      )}
    </Paper>
  );
}
