/** Дзвіночок у верхній панелі: лічильник непрочитаного й останні сповіщення. */

import NotificationsIcon from '@mui/icons-material/Notifications';
import {
  Badge,
  Box,
  Button,
  Divider,
  IconButton,
  List,
  ListItemButton,
  ListItemText,
  Popover,
  Tooltip,
  Typography,
} from '@mui/material';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';

import { notificationsApi } from '@/api/endpoints';
import { t } from '@/i18n/uk';
import { formatDateTime } from '@/lib/format';
import type { AppNotification } from '@/types/api';

const POLL_MS = 30_000;

export function NotificationBell() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [anchor, setAnchor] = useState<HTMLElement | null>(null);

  const countQuery = useQuery({
    queryKey: ['notifications', 'unread'],
    queryFn: notificationsApi.unreadCount,
    refetchInterval: POLL_MS,
  });

  const listQuery = useQuery({
    queryKey: ['notifications', 'popover'],
    queryFn: () => notificationsApi.list(1, 6, 'IN_APP'),
    enabled: Boolean(anchor),
  });

  const refresh = () => queryClient.invalidateQueries({ queryKey: ['notifications'] });

  const readOne = useMutation({
    mutationFn: (id: number) => notificationsApi.markRead(id),
    onSuccess: refresh,
  });
  const readAll = useMutation({ mutationFn: notificationsApi.readAll, onSuccess: refresh });

  const open = (item: AppNotification) => {
    if (!item.is_read) readOne.mutate(item.id);
    setAnchor(null);
    if (item.order_id) navigate(`/orders/${item.order_id}`);
  };

  const unread = countQuery.data ?? 0;

  return (
    <>
      <Tooltip title={t.navNotifications}>
        <IconButton
          onClick={(event) => setAnchor(event.currentTarget)}
          aria-label={t.navNotifications}
        >
          <Badge badgeContent={unread} color="secondary" max={99}>
            <NotificationsIcon />
          </Badge>
        </IconButton>
      </Tooltip>

      <Popover
        open={Boolean(anchor)}
        anchorEl={anchor}
        onClose={() => setAnchor(null)}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
        transformOrigin={{ vertical: 'top', horizontal: 'right' }}
        slotProps={{ paper: { sx: { width: 360, maxWidth: '92vw' } } }}
      >
        <Box
          sx={{
            px: 2,
            py: 1.5,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'space-between',
          }}
        >
          <Typography variant="subtitle1">{t.navNotifications}</Typography>
          <Button size="small" disabled={unread === 0} onClick={() => readAll.mutate()}>
            {t.notificationsReadAll}
          </Button>
        </Box>
        <Divider />
        {listQuery.data && listQuery.data.items.length > 0 ? (
          <List dense disablePadding sx={{ maxHeight: 380, overflow: 'auto' }}>
            {listQuery.data.items.map((item) => (
              <ListItemButton
                key={item.id}
                onClick={() => open(item)}
                sx={{
                  alignItems: 'flex-start',
                  bgcolor: item.is_read ? undefined : 'action.hover',
                }}
              >
                <ListItemText
                  primary={item.subject}
                  secondary={`${item.body} · ${formatDateTime(item.created_at)}`}
                  slotProps={{
                    primary: { fontWeight: item.is_read ? 400 : 700, variant: 'body2' },
                    secondary: { variant: 'caption' },
                  }}
                />
              </ListItemButton>
            ))}
          </List>
        ) : (
          <Typography variant="body2" color="text.secondary" sx={{ p: 3, textAlign: 'center' }}>
            {t.notificationsEmpty}
          </Typography>
        )}
        <Divider />
        <Box sx={{ p: 1, textAlign: 'center' }}>
          <Button
            size="small"
            onClick={() => {
              setAnchor(null);
              navigate('/notifications');
            }}
          >
            {t.navNotifications}
          </Button>
        </Box>
      </Popover>
    </>
  );
}
