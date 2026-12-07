/** Аналітика для диспетчера й адміністратора: KPI, графіки навантаження, експорт у CSV. */

import DownloadIcon from '@mui/icons-material/Download';
import {
  Box,
  Button,
  Paper,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Line,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

import { analyticsApi } from '@/api/endpoints';
import { useNotify } from '@/components/common/NotifyContext';
import { PageHeader } from '@/components/common/PageHeader';
import { ErrorState, LoadingState } from '@/components/common/StateViews';
import { STATUS_LABELS, t } from '@/i18n/uk';
import { errorMessage } from '@/lib/errors';
import { formatMinutes, formatMoney } from '@/lib/format';
import { STATUS_HEX } from '@/lib/statusColors';
import type { AnyOrderStatus } from '@/types/api';

const PRIMARY = '#1B5E9B';
const SECONDARY = '#E07A2F';

function localInput(daysAgo: number): string {
  const date = new Date(Date.now() - daysAgo * 86_400_000);
  const local = new Date(date.getTime() - date.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 10);
}

function Kpi({ label, value, hint }: { label: string; value: string; hint?: string }) {
  return (
    <Paper variant="outlined" sx={{ p: 2 }}>
      <Typography variant="caption" color="text.secondary">
        {label}
      </Typography>
      <Typography variant="h5" sx={{ mt: 0.5 }}>
        {value}
      </Typography>
      {hint ? (
        <Typography variant="caption" color="text.secondary">
          {hint}
        </Typography>
      ) : null}
    </Paper>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Paper variant="outlined" sx={{ p: 2.5 }}>
      <Typography variant="subtitle1" gutterBottom>
        {title}
      </Typography>
      <Box sx={{ width: '100%', height: 280 }}>{children}</Box>
    </Paper>
  );
}

export function AnalyticsPage() {
  const notify = useNotify();
  const [dateFrom, setDateFrom] = useState(localInput(29));
  const [dateTo, setDateTo] = useState(localInput(0));
  const [exporting, setExporting] = useState<string | null>(null);

  const query = useQuery({
    queryKey: ['analytics', dateFrom, dateTo],
    queryFn: () => analyticsApi.overview(dateFrom, dateTo),
    placeholderData: keepPreviousData,
    enabled: Boolean(dateFrom && dateTo && dateFrom <= dateTo),
  });

  const download = async (kind: 'orders' | 'couriers') => {
    setExporting(kind);
    try {
      await analyticsApi.download(kind, dateFrom, dateTo);
      notify(t.analyticsExported);
    } catch (error) {
      notify(errorMessage(error), 'error');
    } finally {
      setExporting(null);
    }
  };

  const data = query.data;

  return (
    <Box>
      <PageHeader
        title={t.analyticsTitle}
        subtitle={t.analyticsSubtitle}
        action={
          <Stack direction={{ xs: 'column', sm: 'row' }} spacing={1}>
            <Button
              variant="outlined"
              startIcon={<DownloadIcon />}
              disabled={exporting !== null}
              onClick={() => download('orders')}
            >
              {t.analyticsExportOrders}
            </Button>
            <Button
              variant="outlined"
              startIcon={<DownloadIcon />}
              disabled={exporting !== null}
              onClick={() => download('couriers')}
            >
              {t.analyticsExportCouriers}
            </Button>
          </Stack>
        }
      />

      <Paper variant="outlined" sx={{ p: 2, mb: 3 }}>
        <Stack direction={{ xs: 'column', sm: 'row' }} spacing={2}>
          <TextField
            type="date"
            label={t.analyticsPeriodFrom}
            value={dateFrom}
            onChange={(event) => setDateFrom(event.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
            sx={{ maxWidth: 220 }}
          />
          <TextField
            type="date"
            label={t.analyticsPeriodTo}
            value={dateTo}
            onChange={(event) => setDateTo(event.target.value)}
            slotProps={{ inputLabel: { shrink: true } }}
            sx={{ maxWidth: 220 }}
          />
        </Stack>
      </Paper>

      {query.isError ? (
        <ErrorState error={query.error} onRetry={() => query.refetch()} />
      ) : !data ? (
        <LoadingState />
      ) : (
        <Stack spacing={3}>
          <Box
            sx={{
              display: 'grid',
              gap: 2,
              gridTemplateColumns: { xs: 'repeat(2, 1fr)', md: 'repeat(4, 1fr)' },
            }}
          >
            <Kpi label={t.analyticsTotal} value={String(data.kpi.total_orders)} />
            <Kpi label={t.analyticsDelivered} value={String(data.kpi.delivered)} />
            <Kpi
              label={t.analyticsSuccessRate}
              value={data.kpi.success_rate != null ? `${data.kpi.success_rate}%` : '-'}
              hint={`${t.analyticsFailed}: ${data.kpi.failed}, ${t.analyticsCancelled.toLowerCase()}: ${data.kpi.cancelled}`}
            />
            <Kpi
              label={t.analyticsAvgTime}
              value={formatMinutes(data.kpi.average_delivery_minutes)}
            />
            <Kpi label={t.analyticsBilled} value={formatMoney(data.kpi.revenue_billed)} />
            <Kpi label={t.analyticsPaid} value={formatMoney(data.kpi.revenue_paid)} />
            <Kpi label={t.analyticsAvgPrice} value={formatMoney(data.kpi.average_price)} />
            <Kpi label={t.analyticsActive} value={String(data.kpi.active_orders)} />
          </Box>

          <ChartCard title={`${t.analyticsByDay} / ${t.analyticsRevenueByDay.toLowerCase()}`}>
            <ResponsiveContainer>
              <ComposedChart
                data={data.by_day.map((point) => ({
                  label: point.date.slice(8, 10) + '.' + point.date.slice(5, 7),
                  orders: point.orders,
                  revenue: Number(point.revenue),
                }))}
              >
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="label" fontSize={12} interval="preserveStartEnd" />
                <YAxis yAxisId="orders" allowDecimals={false} fontSize={12} />
                <YAxis yAxisId="revenue" orientation="right" fontSize={12} />
                <Tooltip />
                <Legend />
                <Bar
                  yAxisId="orders"
                  dataKey="orders"
                  name={t.analyticsTotal}
                  fill={PRIMARY}
                  radius={[4, 4, 0, 0]}
                />
                <Line
                  yAxisId="revenue"
                  dataKey="revenue"
                  name={`${t.analyticsRevenueByDay}, грн`}
                  stroke={SECONDARY}
                  strokeWidth={2}
                  dot={false}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </ChartCard>

          <Box
            sx={{
              display: 'grid',
              gap: 3,
              gridTemplateColumns: { xs: '1fr', lg: '3fr 2fr' },
            }}
          >
            <ChartCard title={t.analyticsByHour}>
              <ResponsiveContainer>
                <BarChart
                  data={data.by_hour.map((point) => ({ ...point, label: `${point.hour}:00` }))}
                >
                  <CartesianGrid strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" fontSize={11} interval={2} />
                  <YAxis allowDecimals={false} fontSize={12} />
                  <Tooltip />
                  <Bar
                    dataKey="orders"
                    name={t.analyticsTotal}
                    fill={SECONDARY}
                    radius={[4, 4, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>

            <ChartCard title={t.analyticsByStatus}>
              <ResponsiveContainer>
                <PieChart>
                  <Pie
                    data={data.by_status
                      .filter((item) => item.count > 0)
                      .map((item) => ({
                        name: STATUS_LABELS[item.key as AnyOrderStatus],
                        value: item.count,
                        key: item.key,
                      }))}
                    dataKey="value"
                    nameKey="name"
                    innerRadius={55}
                    outerRadius={95}
                    paddingAngle={2}
                  >
                    {data.by_status
                      .filter((item) => item.count > 0)
                      .map((item) => (
                        <Cell key={item.key} fill={STATUS_HEX[item.key as AnyOrderStatus]} />
                      ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </Box>

          <Paper variant="outlined">
            <Box sx={{ p: 2.5, pb: 1 }}>
              <Typography variant="subtitle1">{t.analyticsCouriers}</Typography>
            </Box>
            <TableContainer>
              <Table size="small" sx={{ minWidth: 720 }}>
                <TableHead>
                  <TableRow>
                    <TableCell>{t.analyticsColCourier}</TableCell>
                    <TableCell align="right">{t.analyticsColAssigned}</TableCell>
                    <TableCell align="right">{t.analyticsColDelivered}</TableCell>
                    <TableCell align="right">{t.analyticsColFailed}</TableCell>
                    <TableCell align="right">{t.analyticsColActive}</TableCell>
                    <TableCell align="right">{t.analyticsColRate}</TableCell>
                    <TableCell align="right">{t.analyticsColTime}</TableCell>
                    <TableCell align="right">{t.analyticsColRevenue}</TableCell>
                  </TableRow>
                </TableHead>
                <TableBody>
                  {data.couriers.map((courier) => (
                    <TableRow key={courier.courier_id} hover>
                      <TableCell>{courier.courier_name}</TableCell>
                      <TableCell align="right">{courier.assigned_total}</TableCell>
                      <TableCell align="right">{courier.delivered}</TableCell>
                      <TableCell align="right">{courier.failed}</TableCell>
                      <TableCell align="right">{courier.in_progress}</TableCell>
                      <TableCell align="right">
                        {courier.success_rate != null ? `${courier.success_rate}%` : '-'}
                      </TableCell>
                      <TableCell align="right">
                        {formatMinutes(courier.average_delivery_minutes)}
                      </TableCell>
                      <TableCell align="right">{formatMoney(courier.revenue_delivered)}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </TableContainer>
          </Paper>
        </Stack>
      )}
    </Box>
  );
}
