/** Призначення кур'єра: рейтинг кандидатів із поясненнями й автопризначення. */

import AutoFixHighIcon from '@mui/icons-material/AutoFixHigh';
import {
  Alert,
  Box,
  Button,
  Chip,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  LinearProgress,
  Paper,
  Stack,
  Typography,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';

import { ordersApi } from '@/api/endpoints';
import { ErrorState, LoadingState } from '@/components/common/StateViews';
import { t, VEHICLE_TYPE_LABELS } from '@/i18n/uk';

export function AssignCourierDialog({
  open,
  orderId,
  busy = false,
  onAssign,
  onAuto,
  onClose,
}: {
  open: boolean;
  orderId: number;
  busy?: boolean;
  onAssign: (courierId: number) => void;
  onAuto: () => void;
  onClose: () => void;
}) {
  const query = useQuery({
    queryKey: ['orders', orderId, 'suggestions'],
    queryFn: () => ordersApi.suggestions(orderId),
    enabled: open,
    staleTime: 0,
  });

  const items = query.data ?? [];
  const bestId = items.find((item) => item.eligible)?.courier.id;

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullWidth maxWidth="sm">
      <DialogTitle>{t.suggestTitle}</DialogTitle>
      <DialogContent>
        {query.isPending ? (
          <LoadingState />
        ) : query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : items.length === 0 ? (
          <Alert severity="info">{t.noCouriersAvailable}</Alert>
        ) : (
          <Stack spacing={1.5} sx={{ pt: 0.5 }}>
            {items.map((item) => {
              const isBest = item.courier.id === bestId;
              return (
                <Paper
                  key={item.courier.id}
                  variant="outlined"
                  sx={{
                    p: 1.75,
                    opacity: item.eligible ? 1 : 0.6,
                    borderColor: isBest ? 'success.main' : 'divider',
                    borderWidth: isBest ? 2 : 1,
                  }}
                >
                  <Stack direction="row" spacing={2} alignItems="flex-start">
                    <Box sx={{ flex: 1, minWidth: 0 }}>
                      <Stack
                        direction="row"
                        spacing={1}
                        alignItems="center"
                        flexWrap="wrap"
                        useFlexGap
                      >
                        <Typography fontWeight={600}>{item.courier.full_name}</Typography>
                        {isBest ? (
                          <Chip size="small" color="success" label={t.suggestBest} />
                        ) : null}
                        {!item.eligible ? (
                          <Chip
                            size="small"
                            color="error"
                            variant="outlined"
                            label={t.suggestNotEligible}
                          />
                        ) : null}
                        {item.vehicle_type ? (
                          <Chip
                            size="small"
                            variant="outlined"
                            label={VEHICLE_TYPE_LABELS[item.vehicle_type]}
                          />
                        ) : null}
                      </Stack>
                      <Stack direction="row" spacing={1} alignItems="center" sx={{ my: 0.75 }}>
                        <LinearProgress
                          variant="determinate"
                          value={item.score}
                          color={item.eligible ? 'primary' : 'inherit'}
                          sx={{ flex: 1, height: 6, borderRadius: 3 }}
                        />
                        <Typography variant="caption" sx={{ whiteSpace: 'nowrap' }}>
                          {item.score} {t.suggestScore}
                        </Typography>
                      </Stack>
                      <Typography variant="caption" color="text.secondary" component="div">
                        {t.suggestLoad}: {item.active_orders}/{item.max_daily_orders}
                      </Typography>
                      <Box component="ul" sx={{ m: 0, mt: 0.5, pl: 2.25 }}>
                        {item.reasons.map((reason) => (
                          <Typography
                            key={reason}
                            component="li"
                            variant="caption"
                            color="text.secondary"
                          >
                            {reason}
                          </Typography>
                        ))}
                      </Box>
                    </Box>
                    <Button
                      size="small"
                      variant={isBest ? 'contained' : 'outlined'}
                      disabled={!item.eligible || busy}
                      onClick={() => onAssign(item.courier.id)}
                    >
                      {t.suggestAssign}
                    </Button>
                  </Stack>
                </Paper>
              );
            })}
          </Stack>
        )}
      </DialogContent>
      <DialogActions sx={{ justifyContent: 'space-between', px: 3, pb: 2 }}>
        <Button
          startIcon={<AutoFixHighIcon />}
          variant="outlined"
          disabled={busy || bestId === undefined}
          onClick={onAuto}
        >
          {t.suggestAuto}
        </Button>
        <Button onClick={onClose} disabled={busy}>
          {t.actionCancel}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
