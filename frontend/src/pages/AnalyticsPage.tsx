import { useQuery } from '@tanstack/react-query';
import { Box, Button, Stack, Typography } from '@mui/material';
import { analyticsOverview } from '../api/client';

export function AnalyticsPage() {
  const overview = useQuery({ queryKey: ['analytics-overview'], queryFn: analyticsOverview, retry: false });
  const values = overview.data ?? {};
  return <Stack spacing={3}><Box><Typography className="page-heading" variant="h4">Analytics & alerts</Typography><Typography color="text.secondary">Live metrics calculated from current enrolments, classes, payments, and submissions.</Typography></Box><Stack direction={{ xs: 'column', md: 'row' }} gap={2}><Box className="surface" sx={{ p: 2.5, flex: 1 }}><Typography className="section-title">Live overview</Typography><Stack gap={1.5} sx={{ mt: 2 }}>{Object.entries(values).map(([key, value]) => <Box className="data-row" key={key}><Typography sx={{ flex: 1, textTransform: 'capitalize' }}>{key.replace(/_/g, ' ')}</Typography><Typography fontWeight={800}>{value}</Typography></Box>)}{!Object.keys(values).length && <Typography color="text.secondary">Analytics will appear after the API returns role-scoped data.</Typography>}</Stack></Box><Box className="surface" sx={{ p: 2.5, flex: 1 }}><Typography className="section-title">Operational attention</Typography><Stack gap={1.5} sx={{ mt: 2 }}><Box className="data-row"><span className="tag tag-red">Payment holds</span><Typography sx={{ flex: 1 }}>Students beyond the three-day EMI grace period</Typography><Button size="small">View payments</Button></Box><Box className="data-row"><span className="tag tag-orange">Review queue</span><Typography sx={{ flex: 1 }}>Assignments awaiting educator marks</Typography><Button size="small">Review work</Button></Box></Stack></Box></Stack></Stack>;
}
