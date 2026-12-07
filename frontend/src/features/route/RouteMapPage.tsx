import LocalShippingIcon from '@mui/icons-material/LocalShipping';
import TaskAltIcon from '@mui/icons-material/TaskAlt';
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
import { useState } from 'react';
import { Link as RouterLink } from 'react-router-dom';

import { ordersApi } from '@/api/endpoints';
import { courierNextStatuses } from '@/auth/permissions';
import { MapView, type MapMarker } from '@/components/map/MapView';
import { useNotify } from '@/components/common/NotifyContext';
import { PageHeader } from '@/components/common/PageHeader';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateViews';
import { DeliverDialog } from '@/features/orders/DeliverDialog';
import { STATUS_LABELS, t } from '@/i18n/uk';
import { errorMessage } from '@/lib/errors';
import { formatMinutes } from '@/lib/format';
import { STATUS_HEX } from '@/lib/statusColors';
import type { DeliveryProofPayload, OrderStatus } from '@/types/api';

export function RouteMapPage() {
  const notify = useNotify();
  const queryClient = useQueryClient();

  const routeQuery = useQuery({
    queryKey: ['orders', 'route'],
    queryFn: ordersApi.route,
  });

  const [deliverStop, setDeliverStop] = useState<{ orderId: number; recipient: string } | null>(
    null,
  );

  const deliverMutation = useMutation({
    mutationFn: ({ orderId, payload }: { orderId: number; payload: DeliveryProofPayload }) =>
      ordersApi.deliver(orderId, payload),
    onSuccess: async () => {
      notify(t.deliverDone);
      setDeliverStop(null);
      await queryClient.invalidateQueries({ queryKey: ['orders'] });
      await queryClient.invalidateQueries({ queryKey: ['dashboard'] });
    },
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

  const {
    stops,
    total_distance_km: totalDistanceKm,
    road_distance_km: roadDistanceKm,
    duration_min: durationMin,
    geometry,
    routing_source: routingSource,
  } = routeQuery.data;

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
          <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" useFlexGap>
            <LocalShippingIcon color="primary" fontSize="small" />
            {roadDistanceKm != null ? (
              <Typography variant="body2" color="text.secondary">
                {t.routeByRoad}: <strong>{roadDistanceKm.toFixed(1)} км</strong>
              </Typography>
            ) : (
              <Typography variant="body2" color="text.secondary">
                {t.routeTotalDistance}: <strong>{totalDistanceKm.toFixed(1)} км</strong>
              </Typography>
            )}
            {durationMin != null ? (
              <Typography variant="body2" color="text.secondary">
                {t.routeDuration}: <strong>{formatMinutes(durationMin)}</strong>
              </Typography>
            ) : null}
            {stops.length > 1 ? (
              <Chip
                size="small"
                variant="outlined"
                color={routingSource === 'osrm' ? 'success' : 'default'}
                label={routingSource === 'osrm' ? 'OSRM' : t.routeStraight}
              />
            ) : null}
          </Stack>

          <Paper variant="outlined" sx={{ p: 1 }}>
            <MapView
              markers={markers}
              line={geometry.length > 1 ? geometry : undefined}
              lineDashed={routingSource !== 'osrm'}
              routeLine
              height={460}
            />
          </Paper>

          <Paper variant="outlined">
            <List disablePadding>
              {stops.map((stop, index) => {
                const options = courierNextStatuses(stop.status);
                return (
                  <ListItem
                    key={stop.order_id}
                    divider={index < stops.length - 1}
                    sx={{ flexDirection: 'column', alignItems: 'stretch', gap: 1 }}
                  >
                    <ListItemText
                      sx={{ m: 0 }}
                      primary={
                        <Stack
                          direction="row"
                          spacing={1}
                          alignItems="center"
                          flexWrap="wrap"
                          useFlexGap
                        >
                          <Chip label={index + 1} size="small" color="primary" />
                          <Typography variant="body2" fontWeight={600}>
                            {stop.tracking_number}
                          </Typography>
                          <Chip
                            label={
                              stop.stage === 'pickup' ? t.routeStagePickup : t.routeStageDelivery
                            }
                            size="small"
                            variant="outlined"
                          />
                        </Stack>
                      }
                      secondary={stop.address}
                    />

                    <Stack direction="row" spacing={1} flexWrap="wrap" useFlexGap>
                      {stop.status === 'IN_TRANSIT' && stop.stage === 'delivery' ? (
                        <Button
                          size="small"
                          variant="contained"
                          color="success"
                          startIcon={<TaskAltIcon />}
                          onClick={() =>
                            setDeliverStop({
                              orderId: stop.order_id,
                              recipient: stop.recipient_name,
                            })
                          }
                        >
                          {t.deliverAction}
                        </Button>
                      ) : null}
                      {options.map((status) => (
                        <Button
                          key={status}
                          size="small"
                          variant="outlined"
                          disabled={statusMutation.isPending}
                          onClick={() => statusMutation.mutate({ orderId: stop.order_id, status })}
                        >
                          {STATUS_LABELS[status]}
                        </Button>
                      ))}
                      <Button size="small" component={RouterLink} to={`/orders/${stop.order_id}`}>
                        {t.actionView}
                      </Button>
                    </Stack>
                  </ListItem>
                );
              })}
            </List>
          </Paper>
        </Stack>
      )}

      <DeliverDialog
        open={deliverStop !== null}
        defaultRecipient={deliverStop?.recipient ?? ''}
        busy={deliverMutation.isPending}
        error={deliverMutation.isError ? errorMessage(deliverMutation.error) : null}
        onSubmit={(payload) =>
          deliverStop && deliverMutation.mutate({ orderId: deliverStop.orderId, payload })
        }
        onClose={() => {
          deliverMutation.reset();
          setDeliverStop(null);
        }}
      />
    </Box>
  );
}
