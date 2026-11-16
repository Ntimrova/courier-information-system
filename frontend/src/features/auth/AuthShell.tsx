/** Спільна картка для сторінок входу й реєстрації - з ілюстрацією в шапці. */

import { Box, Paper, Stack, Typography } from '@mui/material';
import type { ReactNode } from 'react';

import { DeliveryIllustration } from '@/components/common/DeliveryIllustration';
import { t } from '@/i18n/uk';

export function AuthShell({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle: string;
  children: ReactNode;
}) {
  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        bgcolor: 'background.default',
        backgroundImage:
          'radial-gradient(circle at 10% 10%, rgba(27,94,155,0.08), transparent 40%), ' +
          'radial-gradient(circle at 90% 90%, rgba(224,122,47,0.08), transparent 40%)',
        px: 2,
        py: 4,
      }}
    >
      <Paper
        elevation={0}
        sx={{
          width: '100%',
          maxWidth: 920,
          border: 1,
          borderColor: 'divider',
          overflow: 'hidden',
          display: 'flex',
          flexDirection: { xs: 'column', md: 'row' },
        }}
      >
        <Box
          sx={{
            flex: '0 0 46%',
            display: { xs: 'none', md: 'flex' },
            flexDirection: 'column',
            justifyContent: 'space-between',
            p: 4,
            backgroundImage: 'linear-gradient(160deg, #124874 0%, #1B5E9B 55%, #E07A2F 150%)',
            color: 'common.white',
          }}
        >
          <Stack spacing={0.5}>
            <Typography variant="h6" fontWeight={700}>
              {t.appName}
            </Typography>
            <Typography variant="body2" sx={{ opacity: 0.85 }}>
              {t.appSubtitle}
            </Typography>
          </Stack>
          <DeliveryIllustration />
          <Typography variant="caption" sx={{ opacity: 0.75 }}>
            Замовлення, кур&apos;єри, маршрути та відстеження - в одній системі.
          </Typography>
        </Box>

        <Box sx={{ flex: 1, p: { xs: 3, sm: 4, md: 5 } }}>
          <Stack spacing={0.5} sx={{ mb: 3 }}>
            <Box sx={{ display: { xs: 'block', md: 'none' }, mb: 2 }}>
              <DeliveryIllustration />
            </Box>
            <Typography variant="h5" component="h1">
              {title}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {subtitle}
            </Typography>
          </Stack>
          {children}
        </Box>
      </Paper>
    </Box>
  );
}
