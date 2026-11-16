import {
  Alert,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  MenuItem,
  TextField,
} from '@mui/material';
import { useQuery } from '@tanstack/react-query';
import { useEffect, useState } from 'react';

import { usersApi } from '@/api/endpoints';
import { t } from '@/i18n/uk';

export function AssignCourierDialog({
  open,
  busy = false,
  onAssign,
  onClose,
}: {
  open: boolean;
  busy?: boolean;
  onAssign: (courierId: number) => void;
  onClose: () => void;
}) {
  const [courierId, setCourierId] = useState<number | ''>('');

  const couriersQuery = useQuery({
    queryKey: ['users', 'couriers'],
    queryFn: usersApi.courierOptions,
    enabled: open,
  });

  useEffect(() => {
    if (open) setCourierId('');
  }, [open]);

  const couriers = couriersQuery.data ?? [];

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullWidth maxWidth="xs">
      <DialogTitle>{t.assignCourierTitle}</DialogTitle>
      <DialogContent>
        {couriers.length === 0 && !couriersQuery.isPending ? (
          <Alert severity="info">{t.noCouriersAvailable}</Alert>
        ) : (
          <TextField
            select
            label={t.assignCourierLabel}
            value={courierId}
            onChange={(event) => setCourierId(Number(event.target.value))}
            disabled={couriersQuery.isPending}
            fullWidth
          >
            {couriers.map((courier) => (
              <MenuItem key={courier.id} value={courier.id}>
                {courier.full_name}
              </MenuItem>
            ))}
          </TextField>
        )}
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          {t.actionCancel}
        </Button>
        <Button
          variant="contained"
          disabled={busy || !courierId}
          onClick={() => courierId && onAssign(courierId)}
        >
          {t.actionAssignCourier}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
