import { Box, Paper, Stack, Typography } from '@mui/material';
import { useQuery } from '@tanstack/react-query';

import { ordersApi } from '@/api/endpoints';
import { MapView, type MapMarker } from '@/components/map/MapView';
import { PageHeader } from '@/components/common/PageHeader';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateViews';
import { STATUS_LABELS, t } from '@/i18n/uk';
import { STATUS_HEX } from '@/lib/statusColors';

export function MapPage() {
  const query = useQuery({
    queryKey: ['orders', 'map'],
    queryFn: ordersApi.map,
  });

  if (query.isPending) return <LoadingState />;
  if (query.isError) return <ErrorState error={query.error} onRetry={() => query.refetch()} />;

  const orders = query.data;
  const markers: MapMarker[] = orders.flatMap((order) => {
    const points: MapMarker[] = [];
    if (order.pickup_lat != null && order.pickup_lng != null) {
      points.push({
        id: `${order.id}-pickup`,
        lat: order.pickup_lat,
        lng: order.pickup_lng,
        color: STATUS_HEX[order.status],
        label: `${order.tracking_number} - ${t.routeStagePickup} (${STATUS_LABELS[order.status]})`,
      });
    }
    if (order.delivery_lat != null && order.delivery_lng != null) {
      points.push({
        id: `${order.id}-delivery`,
        lat: order.delivery_lat,
        lng: order.delivery_lng,
        color: STATUS_HEX[order.status],
        label: `${order.tracking_number} - ${t.routeStageDelivery} (${STATUS_LABELS[order.status]})`,
      });
    }
    return points;
  });

  return (
    <Box>
      <PageHeader title={t.mapTitle} subtitle={t.mapSubtitle} />
      {markers.length === 0 ? (
        <Paper variant="outlined">
          <EmptyState title={t.mapEmpty} />
        </Paper>
      ) : (
        <Paper variant="outlined" sx={{ p: 1 }}>
          <MapView markers={markers} height={560} />
        </Paper>
      )}
      <Stack direction="row" spacing={2} flexWrap="wrap" sx={{ mt: 2 }}>
        {Object.entries(STATUS_HEX).map(([status, color]) => (
          <Stack key={status} direction="row" spacing={0.75} alignItems="center">
            <Box sx={{ width: 10, height: 10, borderRadius: '50%', bgcolor: color }} />
            <Typography variant="caption" color="text.secondary">
              {STATUS_LABELS[status as keyof typeof STATUS_LABELS]}
            </Typography>
          </Stack>
        ))}
      </Stack>
    </Box>
  );
}
