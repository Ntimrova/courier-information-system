/** Усі сповіщення: у застосунку та журнал email/SMS. */

import {
  Alert,
  Box,
  Button,
  Chip,
  Divider,
  List,
  ListItem,
  ListItemButton,
  ListItemText,
  Paper,
  Stack,
  Tab,
  Tabs,
  TablePagination,
  Typography,
} from '@mui/material';
import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { notificationsApi } from '@/api/endpoints';
import { PageHeader } from '@/components/common/PageHeader';
import { EmptyState, ErrorState, LoadingState } from '@/components/common/StateViews';
import { CHANNEL_LABELS, t } from '@/i18n/uk';
import { formatDateTime } from '@/lib/format';
import type { AppNotification } from '@/types/api';

const STATUS_TEXT: Record<AppNotification['status'], string> = {
  SENT: t.notificationStatusSent,
  SIMULATED: t.notificationStatusSimulated,
  FAILED: t.notificationStatusFailed,
};

export function NotificationsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState<'app' | 'log'>('app');
  const [page, setPage] = useState(0);
  const pageSize = 15;

  const query = useQuery({
    queryKey: ['notifications', 'page', tab, page],
    queryFn: () =>
      notificationsApi.list(
        page + 1,
        pageSize,
        tab === 'app' ? 'IN_APP' : undefined,
        tab === 'log',
      ),
    placeholderData: keepPreviousData,
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['notifications'] });
  const readOne = useMutation({
    mutationFn: (id: number) => notificationsApi.markRead(id),
    onSuccess: refresh,
  });
  const readAll = useMutation({ mutationFn: notificationsApi.readAll, onSuccess: refresh });

  const items = query.data?.items ?? [];

  return (
    <Box>
      <PageHeader
        title={t.notificationsTitle}
        subtitle={t.notificationsSubtitle}
        action={
          tab === 'app' ? (
            <Button
              variant="outlined"
              onClick={() => readAll.mutate()}
              disabled={readAll.isPending}
            >
              {t.notificationsReadAll}
            </Button>
          ) : undefined
        }
      />

      <Paper variant="outlined">
        <Tabs
          value={tab}
          onChange={(_, value: 'app' | 'log') => {
            setTab(value);
            setPage(0);
          }}
          sx={{ px: 1 }}
        >
          <Tab value="app" label={t.notificationsTabApp} />
          <Tab value="log" label={t.notificationsTabLog} />
        </Tabs>
        <Divider />

        {tab === 'log' ? (
          <Alert severity="info" icon={false} sx={{ m: 2 }}>
            {t.notificationsLogHint}
          </Alert>
        ) : null}

        {query.isError ? (
          <ErrorState error={query.error} onRetry={() => query.refetch()} />
        ) : query.isPending ? (
          <LoadingState />
        ) : items.length === 0 ? (
          <EmptyState title={t.notificationsEmpty} />
        ) : (
          <List disablePadding>
            {items.map((item, index) => {
              const content = (
                <ListItemText
                  primary={
                    <Stack
                      direction="row"
                      spacing={1}
                      alignItems="center"
                      flexWrap="wrap"
                      useFlexGap
                    >
                      <Typography fontWeight={item.is_read ? 400 : 700}>{item.subject}</Typography>
                      {tab === 'log' ? (
                        <>
                          <Chip
                            size="small"
                            variant="outlined"
                            label={CHANNEL_LABELS[item.channel]}
                          />
                          <Chip
                            size="small"
                            color={
                              item.status === 'FAILED'
                                ? 'error'
                                : item.status === 'SENT'
                                  ? 'success'
                                  : 'default'
                            }
                            label={STATUS_TEXT[item.status]}
                          />
                        </>
                      ) : null}
                    </Stack>
                  }
                  secondary={`${item.body}${tab === 'log' ? ` · ${item.recipient}` : ''} · ${formatDateTime(item.created_at)}`}
                />
              );
              return tab === 'app' ? (
                <ListItemButton
                  key={item.id}
                  divider={index < items.length - 1}
                  sx={{ bgcolor: item.is_read ? undefined : 'action.hover' }}
                  onClick={() => {
                    if (!item.is_read) readOne.mutate(item.id);
                    if (item.order_id) navigate(`/orders/${item.order_id}`);
                  }}
                >
                  {content}
                </ListItemButton>
              ) : (
                <ListItem key={item.id} divider={index < items.length - 1}>
                  {content}
                </ListItem>
              );
            })}
          </List>
        )}

        {query.data ? (
          <TablePagination
            component="div"
            count={query.data.meta.total}
            page={page}
            onPageChange={(_, next) => setPage(next)}
            rowsPerPage={pageSize}
            rowsPerPageOptions={[pageSize]}
            labelDisplayedRows={({ from, to, count }) => `${from}-${to} ${t.paginationOf} ${count}`}
          />
        ) : null}
      </Paper>
    </Box>
  );
}
