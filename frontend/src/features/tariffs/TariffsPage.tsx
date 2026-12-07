/** Тарифна сітка: перегляд (диспетчер), редагування (адміністратор) і калькулятор. */

import CalculateIcon from '@mui/icons-material/Calculate';
import {
  Alert,
  Box,
  Button,
  Divider,
  MenuItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { tariffsApi } from '@/api/endpoints';
import { useAuth } from '@/auth/useAuth';
import { useNotify } from '@/components/common/NotifyContext';
import { PageHeader } from '@/components/common/PageHeader';
import { ErrorState, LoadingState } from '@/components/common/StateViews';
import { DELIVERY_TYPE_LABELS, PACKAGE_SIZE_LABELS, t } from '@/i18n/uk';
import { errorMessage } from '@/lib/errors';
import { formatMoney } from '@/lib/format';
import {
  DELIVERY_TYPES,
  PACKAGE_SIZES,
  type DeliveryType,
  type PackageSize,
  type Tariff,
} from '@/types/api';

type TariffForm = Omit<Tariff, 'updated_at'>;

const FIELDS: { key: keyof TariffForm; label: string }[] = [
  { key: 'base_fee', label: t.tariffBaseFee },
  { key: 'per_kg', label: t.tariffPerKg },
  { key: 'per_km', label: t.tariffPerKm },
  { key: 'size_small_multiplier', label: t.tariffSmall },
  { key: 'size_medium_multiplier', label: t.tariffMedium },
  { key: 'size_large_multiplier', label: t.tariffLarge },
  { key: 'express_multiplier', label: t.tariffExpress },
  { key: 'min_price', label: t.tariffMin },
];

function Calculator() {
  const [weight, setWeight] = useState('2');
  const [distance, setDistance] = useState('10');
  const [size, setSize] = useState<PackageSize>('SMALL');
  const [type, setType] = useState<DeliveryType>('STANDARD');

  const numericWeight = Number(weight.replace(',', '.'));
  const numericDistance = Number(distance.replace(',', '.'));
  const valid = numericWeight > 0 && numericWeight <= 1000 && numericDistance >= 0;

  const query = useQuery({
    queryKey: ['quote', 'calculator', weight, distance, size, type],
    queryFn: () =>
      tariffsApi.quote({
        package_weight: String(numericWeight),
        package_size: size,
        delivery_type: type,
        distance_km: numericDistance,
      }),
    enabled: valid,
    retry: false,
  });

  return (
    <Paper variant="outlined" sx={{ p: 2.5 }}>
      <Stack direction="row" spacing={1} alignItems="center" sx={{ mb: 1 }}>
        <CalculateIcon color="primary" />
        <Typography variant="subtitle1">{t.tariffCalcTitle}</Typography>
      </Stack>
      <Divider sx={{ mb: 2 }} />
      <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2} flexWrap="wrap" useFlexGap>
        <TextField
          label={t.tariffCalcWeight}
          value={weight}
          onChange={(e) => setWeight(e.target.value)}
        />
        <TextField
          label={t.tariffCalcDistance}
          value={distance}
          onChange={(e) => setDistance(e.target.value)}
        />
        <TextField
          select
          label={t.fieldPackageSize}
          value={size}
          onChange={(e) => setSize(e.target.value as PackageSize)}
        >
          {PACKAGE_SIZES.map((value) => (
            <MenuItem key={value} value={value}>
              {PACKAGE_SIZE_LABELS[value]}
            </MenuItem>
          ))}
        </TextField>
        <TextField
          select
          label={t.fieldDeliveryType}
          value={type}
          onChange={(e) => setType(e.target.value as DeliveryType)}
        >
          {DELIVERY_TYPES.map((value) => (
            <MenuItem key={value} value={value}>
              {DELIVERY_TYPE_LABELS[value]}
            </MenuItem>
          ))}
        </TextField>
      </Stack>
      <Stack direction="row" justifyContent="space-between" alignItems="baseline" sx={{ mt: 2 }}>
        <Typography color="text.secondary">{t.quoteTotal}</Typography>
        <Typography variant="h4" color="primary">
          {query.data ? formatMoney(query.data.total) : '-'}
        </Typography>
      </Stack>
    </Paper>
  );
}

export function TariffsPage() {
  const { user } = useAuth();
  const notify = useNotify();
  const queryClient = useQueryClient();
  const isAdmin = user?.role === 'ADMIN';

  const query = useQuery({ queryKey: ['tariffs'], queryFn: tariffsApi.get });
  const [form, setForm] = useState<TariffForm | null>(null);

  useEffect(() => {
    if (query.data) {
      const { updated_at: _ignored, ...rest } = query.data;
      void _ignored;
      setForm(rest);
    }
  }, [query.data]);

  const mutation = useMutation({
    mutationFn: (payload: TariffForm) => tariffsApi.update(payload),
    onSuccess: async () => {
      notify(t.tariffSaved);
      await queryClient.invalidateQueries({ queryKey: ['tariffs'] });
      await queryClient.invalidateQueries({ queryKey: ['quote'] });
    },
    onError: (error) => notify(errorMessage(error), 'error'),
  });

  if (query.isPending || !form) return <LoadingState />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;

  return (
    <Box>
      <PageHeader title={t.tariffsTitle} subtitle={t.tariffsSubtitle} />
      <Stack spacing={3}>
        {!isAdmin ? <Alert severity="info">{t.tariffReadOnly}</Alert> : null}

        <Paper variant="outlined" sx={{ p: 2.5 }}>
          <Box
            sx={{
              display: 'grid',
              gap: 2,
              gridTemplateColumns: { xs: '1fr', sm: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' },
            }}
          >
            {FIELDS.map(({ key, label }) => (
              <TextField
                key={key}
                label={label}
                value={form[key]}
                disabled={!isAdmin}
                onChange={(event) => setForm({ ...form, [key]: event.target.value })}
                slotProps={{ htmlInput: { inputMode: 'decimal' } }}
              />
            ))}
          </Box>
          {isAdmin ? (
            <Stack direction="row" justifyContent="flex-end" sx={{ mt: 2 }}>
              <Button
                variant="contained"
                disabled={mutation.isPending}
                onClick={() => mutation.mutate(form)}
              >
                {t.actionSave}
              </Button>
            </Stack>
          ) : null}
        </Paper>

        <Calculator />
      </Stack>
    </Box>
  );
}
