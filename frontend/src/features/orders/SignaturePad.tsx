/** Поле для підпису пальцем або мишею. Повертає PNG у вигляді data URL. */

import { Box, Button, Stack, Typography } from '@mui/material';
import { useEffect, useRef } from 'react';

import { t } from '@/i18n/uk';

const WIDTH = 520;
const HEIGHT = 180;

export function SignaturePad({
  onChange,
  resetKey,
}: {
  onChange: (dataUrl: string | null) => void;
  /** Зміна значення очищує полотно (наприклад, при повторному відкритті діалогу). */
  resetKey?: number;
}) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawing = useRef(false);

  const clear = () => {
    const canvas = canvasRef.current;
    canvas?.getContext('2d')?.clearRect(0, 0, WIDTH, HEIGHT);
    onChange(null);
  };

  useEffect(() => {
    canvasRef.current?.getContext('2d')?.clearRect(0, 0, WIDTH, HEIGHT);
  }, [resetKey]);

  const point = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) / rect.width) * WIDTH,
      y: ((event.clientY - rect.top) / rect.height) * HEIGHT,
    };
  };

  const start = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const context = event.currentTarget.getContext('2d');
    if (!context) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    drawing.current = true;
    const { x, y } = point(event);
    context.lineWidth = 3;
    context.lineCap = 'round';
    context.lineJoin = 'round';
    context.strokeStyle = '#1e293b';
    context.beginPath();
    context.moveTo(x, y);
    context.lineTo(x + 0.01, y);
    context.stroke();
  };

  const move = (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    const context = event.currentTarget.getContext('2d');
    if (!context) return;
    const { x, y } = point(event);
    context.lineTo(x, y);
    context.stroke();
  };

  const end = (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawing.current) return;
    drawing.current = false;
    onChange(event.currentTarget.toDataURL('image/png'));
  };

  return (
    <Stack spacing={1}>
      <Typography variant="caption" color="text.secondary">
        {t.deliverSignatureHint}
      </Typography>
      <Box
        sx={{
          border: '1px dashed',
          borderColor: 'divider',
          borderRadius: 2,
          bgcolor: '#fff',
          lineHeight: 0,
          overflow: 'hidden',
        }}
      >
        <canvas
          ref={canvasRef}
          width={WIDTH}
          height={HEIGHT}
          onPointerDown={start}
          onPointerMove={move}
          onPointerUp={end}
          onPointerCancel={end}
          style={{ width: '100%', height: 'auto', touchAction: 'none', cursor: 'crosshair' }}
          aria-label={t.deliverSignature}
        />
      </Box>
      <Box>
        <Button size="small" onClick={clear}>
          {t.deliverClear}
        </Button>
      </Box>
    </Stack>
  );
}
