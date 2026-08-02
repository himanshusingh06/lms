import { Box, LinearProgress, Paper, Skeleton, Stack, Typography } from '@mui/material';
import AutoStoriesIcon from '@mui/icons-material/AutoStories';

export function AppPreloader({ label = 'Preparing your learning workspace' }: { label?: string }) {
  return (
    <Box sx={{ minHeight: '60vh', display: 'grid', placeItems: 'center' }}>
      <Paper sx={{ width: 'min(460px, 92vw)', p: 3 }}>
        <Stack spacing={2} alignItems="center">
          <AutoStoriesIcon color="primary" sx={{ fontSize: 46 }} />
          <Typography fontWeight={800}>{label}</Typography>
          <LinearProgress sx={{ width: '100%' }} />
        </Stack>
      </Paper>
    </Box>
  );
}

export function ListSkeleton({ rows = 4 }: { rows?: number }) {
  return (
    <Stack spacing={2}>
      {Array.from({ length: rows }).map((_, index) => (
        <Paper key={index} sx={{ p: 2 }}>
          <Skeleton width="45%" height={28} />
          <Skeleton width="75%" />
          <Skeleton width="30%" />
        </Paper>
      ))}
    </Stack>
  );
}
