import LocalShippingIcon from '@mui/icons-material/LocalShipping';
import {
  Box,
  Button,
  Chip,
  List,
  ListItem,
  ListItemText,
  Paper,
  Stack,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Link as RouterLink } from 'react-router-dom';

import { ordersApi } from '@/api/endpoints';
import { courierNextStatuses } from '@/auth/permissions';
import { MapView, type MapMarker } from '@/components/map/MapView';
import { useNotify } from '@/components/common/NotifyContext';
import { PageHeader } from '@/components/common/PageHeader';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateViews';
import { STATUS_LABELS, t } from '@/i18n/uk';
import { errorMessage } from '@/lib/errors';
import { STATUS_HEX } from '@/lib/statusColors';
import type { OrderStatus } from '@/types/api';

export function RouteMapPage() {
  const notify = useNotify();
  const queryClient = useQueryClient();

  const routeQuery = useQuery({
    queryKey: ['orders', 'route'],
    queryFn: ordersApi.route,
  });

  const statusMutation = useMutation({
    mutationFn: ({ orderId, status }: { orderId: number; status: OrderStatus }) =>
      ordersApi.changeStatus(orderId, status),
    onSuccess: async () => {
      notify(t.orderStatusChanged);
      await queryClient.invalidateQueries({ queryKey: ['orders'] });
      await queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
    onError: (error) => notify(errorMessage(error), 'error'),
  });

  if (routeQuery.isPending) return <LoadingState />;
  if (routeQuery.isError) {
    return <ErrorState error={routeQuery.error} onRetry={() => routeQuery.refetch()} />;
  }

  const { stops, total_distance_km: totalDistanceKm } = routeQuery.data;

  const markers: MapMarker[] = stops.map((stop, index) => ({
    id: stop.order_id,
    lat: stop.lat,
    lng: stop.lng,
    color: STATUS_HEX[stop.status],
    label: `${index + 1}. ${stop.tracking_number} - ${
      stop.stage === 'pickup' ? t.routeStagePickup : t.routeStageDelivery
    }`,
    order: index + 1,
  }));

  return (
    <Box>
      <PageHeader title={t.routeTitle} subtitle={t.routeSubtitle} />

      {stops.length === 0 ? (
        <Paper variant="outlined">
          <EmptyState title={t.routeEmpty} />
        </Paper>
      ) : (
        <Stack spacing={3}>
          <Stack direction="row" spacing={1} alignItems="center">
            <LocalShippingIcon color="primary" fontSize="small" />
            <Typography variant="body2" color="text.secondary">
              {t.routeTotalDistance}: <strong>{totalDistanceKm.toFixed(1)} км</strong>
            </Typography>
          </Stack>

          <Paper variant="outlined" sx={{ p: 1 }}>
            <MapView markers={markers} routeLine />
          </Paper>

          <Paper variant="outlined">
            <List disablePadding>
              {stops.map((stop, index) => {
                const options = courierNextStatuses(stop.status);
                return (
                  <ListItem
                    key={stop.order_id}
                    divider={index < stops.length - 1}
                    secondaryAction={
                      <Stack direction="row" spacing={1}>
                        {options.map((status) => (
                          <Button
                            key={status}
                            size="small"
                            variant="outlined"
                            disabled={statusMutation.isPending}
                            onClick={() =>
                              statusMutation.mutate({ orderId: stop.order_id, status })
                            }
                          >
                            {STATUS_LABELS[status]}
                          </Button>
                        ))}
                        <Button
                          size="small"
                          component={RouterLink}
                          to={`/orders/${stop.order_id}`}
                        >
                          {t.actionView}
                        </Button>
                      </Stack>
                    }
                  >
                    <ListItemText
                      primary={
                        <Stack direction="row" spacing={1} alignItems="center">
                          <Chip label={index + 1} size="small" color="primary" />
                          <Typography variant="body2" fontWeight={600}>
                            {stop.tracking_number}
                          </Typography>
                          <Chip
                            label={stop.stage === 'pickup' ? t.routeStagePickup : t.routeStageDelivery}
                            size="small"
                            variant="outlined"
                          />
                        </Stack>
                      }
                      secondary={stop.address}
                      sx={{ pr: 20 }}
                    />
                  </ListItem>
                );
              })}
            </List>
          </Paper>
        </Stack>
      )}
    </Box>
  );
}
