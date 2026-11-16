import SearchIcon from '@mui/icons-material/Search';
import LocalShippingIcon from '@mui/icons-material/LocalShipping';
import {
  Box,
  Button,
  Link,
  Paper,
  Stack,
  Step,
  StepLabel,
  Stepper,
  TextField,
  Typography,
} from '@mui/material';
import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { Link as RouterLink, useSearchParams } from 'react-router-dom';

import { trackingApi } from '@/api/endpoints';
import { ErrorState } from '@/components/common/StateViews';
import { STATUS_LABELS, t } from '@/i18n/uk';
import { formatDate, formatDateTime } from '@/lib/format';

const JOURNEY_STATUSES = [
  'CREATED',
  'CONFIRMED',
  'WAITING_FOR_COURIER',
  'COURIER_ASSIGNED',
  'PICKED_UP',
  'IN_TRANSIT',
  'DELIVERED',
] as const;

export function TrackingPage() {
  const [searchParams] = useSearchParams();
  const [value, setValue] = useState(searchParams.get('number') ?? '');

  const mutation = useMutation({
    mutationFn: (trackingNumber: string) => trackingApi.track(trackingNumber),
  });

  const result = mutation.data;
  const activeStep = result ? JOURNEY_STATUSES.indexOf(result.status as never) : -1;
  const isTerminalFailure = result?.status === 'DELIVERY_FAILED' || result?.status === 'CANCELLED';

  return (
    <Box
      sx={{
        minHeight: '100vh',
        bgcolor: 'background.default',
        backgroundImage:
          'radial-gradient(circle at 15% 20%, rgba(27,94,155,0.08), transparent 45%), ' +
          'radial-gradient(circle at 85% 0%, rgba(224,122,47,0.08), transparent 40%)',
        px: 2,
        py: 6,
      }}
    >
      <Stack spacing={3} sx={{ maxWidth: 640, mx: 'auto' }}>
        <Stack spacing={1} alignItems="center" textAlign="center">
          <LocalShippingIcon color="primary" sx={{ fontSize: 40 }} />
          <Typography variant="h4" component="h1">
            {t.trackingTitle}
          </Typography>
          <Typography color="text.secondary">{t.trackingSubtitle}</Typography>
        </Stack>

        <Paper
          elevation={0}
          sx={{ p: { xs: 2.5, sm: 3 }, border: 1, borderColor: 'divider' }}
        >
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            spacing={1.5}
            component="form"
            onSubmit={(event) => {
              event.preventDefault();
              if (value.trim()) mutation.mutate(value.trim());
            }}
          >
            <TextField
              placeholder={t.trackingPlaceholder}
              value={value}
              onChange={(event) => setValue(event.target.value)}
              autoFocus
              sx={{ flex: 1 }}
            />
            <Button
              type="submit"
              variant="contained"
              startIcon={<SearchIcon />}
              disabled={!value.trim() || mutation.isPending}
              sx={{ px: 3 }}
            >
              {t.trackingButton}
            </Button>
          </Stack>
        </Paper>

        {mutation.isError ? (
          <Paper variant="outlined">
            <ErrorState error={mutation.error} />
          </Paper>
        ) : null}

        {result ? (
          <Paper elevation={0} sx={{ p: { xs: 2.5, sm: 3 }, border: 1, borderColor: 'divider' }}>
            <Stack spacing={2.5}>
              <Box>
                <Typography variant="overline" color="text.secondary">
                  {result.tracking_number}
                </Typography>
                <Typography variant="h5">{result.status_label}</Typography>
                <Typography variant="body2" color="text.secondary">
                  {t.fieldDesiredDate}: {formatDate(result.desired_delivery_date)}
                </Typography>
              </Box>

              {!isTerminalFailure ? (
                <Stepper
                  activeStep={activeStep}
                  alternativeLabel
                  sx={{ overflowX: 'auto', py: 1 }}
                >
                  {JOURNEY_STATUSES.map((status) => (
                    <Step key={status}>
                      <StepLabel>{STATUS_LABELS[status]}</StepLabel>
                    </Step>
                  ))}
                </Stepper>
              ) : null}

              <Stack spacing={1.5} divider={<Box sx={{ borderTop: 1, borderColor: 'divider' }} />}>
                {[...result.history].reverse().map((entry, index) => (
                  <Stack key={index} direction="row" spacing={2} justifyContent="space-between">
                    <Box>
                      <Typography variant="body2" fontWeight={600}>
                        {entry.status_label}
                      </Typography>
                      {entry.comment ? (
                        <Typography variant="caption" color="text.secondary">
                          {entry.comment}
                        </Typography>
                      ) : null}
                    </Box>
                    <Typography variant="caption" color="text.secondary" sx={{ whiteSpace: 'nowrap' }}>
                      {formatDateTime(entry.created_at)}
                    </Typography>
                  </Stack>
                ))}
              </Stack>
            </Stack>
          </Paper>
        ) : null}

        <Typography variant="body2" align="center" color="text.secondary">
          <Link component={RouterLink} to="/login">
            {t.trackingBackToSite}
          </Link>
        </Typography>
      </Stack>
    </Box>
  );
}
