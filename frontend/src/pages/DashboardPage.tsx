import { Box, Button, Grid, Stack, Typography } from '@mui/material';
import CalendarTodayRoundedIcon from '@mui/icons-material/CalendarTodayRounded';
import ArrowOutwardRoundedIcon from '@mui/icons-material/ArrowOutwardRounded';
import { Link } from 'react-router-dom';
import { dashboard, isSessionJoinable, me } from '../api/client';
import { useQuery } from '@tanstack/react-query';

export function DashboardPage() {
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const live = useQuery({ queryKey: ['dashboard'], queryFn: dashboard, retry: false });
  const data = live.data;
  const isStudent = profile.data?.role === 'student';
  const next = data?.schedules?.[0];
  const metrics = data?.metrics ?? {};
  const cards = isStudent
    ? [
        ['Enrolled courses', metrics.enrolled_courses ?? 0],
        ['Attendance', `${metrics.attendance_percent ?? 0}%`],
        ['Upcoming dues', metrics.pending_payments ?? 0],
        ['Assignments', data?.assignments?.length ?? 0],
      ]
    : [
        ['Active students', metrics.students ?? 0],
        ['Scheduled sessions', metrics.classes ?? 0],
        ['Payment attention', metrics.pending_payments ?? 0],
        ['Assignments', metrics.assignments ?? 0],
      ];

  return (
    <Stack spacing={3}>
      <Box>
        <Typography className="page-heading" variant="h4">
          Welcome{profile.data?.full_name ? `, ${profile.data.full_name.split(' ')[0]}` : ''}
        </Typography>
        <Typography color="text.secondary">
          Your live learning workspace, based on the latest course activity.
        </Typography>
      </Box>

      {isStudent && next && (
        <Box className="nextup-card">
          <Stack
            direction={{ xs: 'column', sm: 'row' }}
            justifyContent="space-between"
            alignItems={{ sm: 'center' }}
            gap={3}
          >
            <Stack direction={{ xs: 'column', sm: 'row' }} gap={2.5} alignItems={{ sm: 'center' }}>
              <Box className="nextup-time">
                <Typography className="nextup-time-number">{next.start_time}</Typography>
                <Typography className="nextup-time-label">STARTS</Typography>
              </Box>

              <Box>
                <Typography className="nextup-chip">YOUR NEXT SESSION</Typography>
                <Typography variant="h6" fontWeight={900} sx={{ mt: 1.2 }}>
                  {next.topic}
                </Typography>
                <Stack direction="row" gap={1} alignItems="center" flexWrap="wrap" sx={{ mt: 0.8 }}>
                  <Typography className="nextup-meta">{next.scheduled_date}</Typography>
                  <Box className="nextup-dot" />
                  <Typography className="nextup-meta">{next.end_time} finish</Typography>
                </Stack>
              </Box>
            </Stack>

            <Stack alignItems={{ xs: 'stretch', sm: 'flex-end' }} spacing={1} sx={{ minWidth: { sm: 232 } }}>
              <Box className="nextup-status">
                <Box className="nextup-pulse" />
                Live session ready
              </Box>

              {isSessionJoinable(next) ? (
                <Button
                  component="a"
                  href={next.meeting_link}
                  target="_blank"
                  variant="contained"
                  color="inherit"
                  endIcon={<ArrowOutwardRoundedIcon />}
                  className="nextup-cta"
                >
                  Join live now
                </Button>
              ) : (
                <Button
                  component={Link}
                  to="/app/attendance"
                  variant="outlined"
                  color="inherit"
                  className="nextup-cta alternate"
                >
                  View schedule
                </Button>
              )}
            </Stack>
          </Stack>
        </Box>
      )}

      <Grid container spacing={2}>
        {cards.map(([label, value]) => (
          <Grid item xs={6} md={3} key={String(label)}>
            <Box className="metric-card">
              <Typography className="metric-label">{label}</Typography>
              <Typography className="metric-value" sx={{ mt: 1 }}>
                {value}
              </Typography>
            </Box>
          </Grid>
        ))}
      </Grid>

      <Grid container spacing={2.5}>
        <Grid item xs={12} lg={7}>
          <Box className="surface" sx={{ p: 2.5 }}>
            <Stack direction="row" justifyContent="space-between">
              <Typography className="section-title">Upcoming schedule</Typography>
              <Button component={Link} to="/app/attendance" size="small">View all</Button>
            </Stack>
            <Stack gap={0} sx={{ mt: 1 }}>
              {data?.schedules?.length ? (
                data.schedules.slice(0, 5).map((item) => (
                  <Box className="data-row" key={item.id}>
                    <CalendarTodayRoundedIcon color="primary" />
                    <Box>
                      <Typography fontWeight={700}>{item.topic}</Typography>
                      <Typography className="section-sub">{item.scheduled_date} · {item.start_time}</Typography>
                    </Box>
                  </Box>
                ))
              ) : (
                <Box className="empty-state">No upcoming schedule has been published.</Box>
              )}
            </Stack>
          </Box>
        </Grid>

        <Grid item xs={12} lg={5}>
          <Box className="surface" sx={{ p: 2.5, height: '100%' }}>
            <Typography className="section-title">Announcements</Typography>
            <Stack gap={1} sx={{ mt: 1 }}>
              {data?.announcements?.length ? (
                data.announcements.map((item) => (
                  <Box className="data-row" key={item.id}>
                    <Box>
                      <Typography fontWeight={700}>{item.title}</Typography>
                      <Typography className="section-sub">{item.body}</Typography>
                    </Box>
                  </Box>
                ))
              ) : (
                <Box className="empty-state">No announcements yet.</Box>
              )}
            </Stack>
          </Box>
        </Grid>
      </Grid>
    </Stack>
  );
}
