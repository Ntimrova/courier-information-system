/** Підтвердження доставки: підпис одержувача та/або фото вручення. */

import AddAPhotoIcon from '@mui/icons-material/AddAPhoto';
import {
  Alert,
  Box,
  Button,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { useEffect, useRef, useState } from 'react';

import { SignaturePad } from '@/features/orders/SignaturePad';
import { t } from '@/i18n/uk';
import { fileToResizedDataUrl } from '@/lib/image';
import type { DeliveryProofPayload } from '@/types/api';

export function DeliverDialog({
  open,
  defaultRecipient,
  busy = false,
  error,
  onSubmit,
  onClose,
}: {
  open: boolean;
  defaultRecipient: string;
  busy?: boolean;
  error?: string | null;
  onSubmit: (payload: DeliveryProofPayload) => void;
  onClose: () => void;
}) {
  const [recipient, setRecipient] = useState(defaultRecipient);
  const [signature, setSignature] = useState<string | null>(null);
  const [photo, setPhoto] = useState<string | null>(null);
  const [note, setNote] = useState('');
  const [photoError, setPhotoError] = useState<string | null>(null);
  const [resetKey, setResetKey] = useState(0);
  const fileInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!open) return;
    setRecipient(defaultRecipient);
    setSignature(null);
    setPhoto(null);
    setNote('');
    setPhotoError(null);
    setResetKey((value) => value + 1);
  }, [open, defaultRecipient]);

  const handleFile = async (file: File | undefined) => {
    if (!file) return;
    setPhotoError(null);
    try {
      setPhoto(await fileToResizedDataUrl(file));
    } catch (problem) {
      setPhotoError(problem instanceof Error ? problem.message : String(problem));
    }
  };

  const canSubmit = Boolean(signature || photo) && recipient.trim().length >= 2;

  return (
    <Dialog open={open} onClose={busy ? undefined : onClose} fullWidth maxWidth="sm">
      <DialogTitle>{t.deliverTitle}</DialogTitle>
      <DialogContent>
        <Stack spacing={2.5} sx={{ pt: 1 }}>
          {error ? <Alert severity="error">{error}</Alert> : null}
          <TextField
            label={t.deliverRecipient}
            value={recipient}
            onChange={(event) => setRecipient(event.target.value)}
          />

          <Box>
            <Typography variant="subtitle2" gutterBottom>
              {t.deliverSignature}
            </Typography>
            <SignaturePad onChange={setSignature} resetKey={resetKey} />
          </Box>

          <Box>
            <Typography variant="subtitle2" gutterBottom>
              {t.deliverPhoto}
            </Typography>
            <input
              ref={fileInput}
              type="file"
              accept="image/*"
              capture="environment"
              hidden
              onChange={(event) => {
                void handleFile(event.target.files?.[0]);
                event.target.value = '';
              }}
            />
            <Stack direction="row" spacing={2} alignItems="center">
              <Button
                variant="outlined"
                startIcon={<AddAPhotoIcon />}
                onClick={() => fileInput.current?.click()}
              >
                {t.deliverAddPhoto}
              </Button>
              {photo ? (
                <Box
                  component="img"
                  src={photo}
                  alt={t.deliverPhoto}
                  sx={{ height: 72, borderRadius: 1.5, border: 1, borderColor: 'divider' }}
                />
              ) : null}
            </Stack>
            {photoError ? (
              <Typography variant="caption" color="error">
                {photoError}
              </Typography>
            ) : null}
          </Box>

          <TextField
            label={t.deliverNote}
            value={note}
            onChange={(event) => setNote(event.target.value)}
            slotProps={{ htmlInput: { maxLength: 500 } }}
          />
          {!signature && !photo ? (
            <Typography variant="caption" color="text.secondary">
              {t.deliverNeedProof}
            </Typography>
          ) : null}
        </Stack>
      </DialogContent>
      <DialogActions>
        <Button onClick={onClose} disabled={busy}>
          {t.actionCancel}
        </Button>
        <Button
          variant="contained"
          color="success"
          disabled={!canSubmit || busy}
          onClick={() =>
            onSubmit({
              recipient_name: recipient.trim(),
              signature_data: signature,
              photo_data: photo,
              note: note.trim() || undefined,
            })
          }
        >
          {t.deliverAction}
        </Button>
      </DialogActions>
    </Dialog>
  );
}
