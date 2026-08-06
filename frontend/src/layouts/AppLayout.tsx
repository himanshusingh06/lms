import { PropsWithChildren, ReactNode } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Box, Button, Chip, Divider, IconButton, Stack, Typography } from '@mui/material';
import DashboardRoundedIcon from '@mui/icons-material/DashboardRounded';
import MenuBookRoundedIcon from '@mui/icons-material/MenuBookRounded';
import CalendarMonthRoundedIcon from '@mui/icons-material/CalendarMonthRounded';
import AssignmentRoundedIcon from '@mui/icons-material/AssignmentRounded';
import PeopleAltRoundedIcon from '@mui/icons-material/PeopleAltRounded';
import InsightsRoundedIcon from '@mui/icons-material/InsightsRounded';
import PaymentsRoundedIcon from '@mui/icons-material/PaymentsRounded';
import NotificationsNoneRoundedIcon from '@mui/icons-material/NotificationsNoneRounded';
import LogoutRoundedIcon from '@mui/icons-material/LogoutRounded';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import { getPage, instituteName, me, type User } from '../api/client';

const nav: Array<{ label: string; path: string; icon: ReactNode; roles?: User['role'][] }> = [
  { label: 'Overview', path: '/app/dashboard', icon: <DashboardRoundedIcon /> },
  { label: 'Courses', path: '/app/courses', icon: <MenuBookRoundedIcon /> },
  { label: 'Calendar', path: '/app/schedule', icon: <CalendarMonthRoundedIcon /> },
  { label: 'Attendance', path: '/app/attendance', icon: <CalendarMonthRoundedIcon /> },
  { label: 'Assignments', path: '/app/assignments', icon: <AssignmentRoundedIcon /> },
  { label: 'Payments', path: '/app/payments', icon: <PaymentsRoundedIcon />, roles: ['student', 'staff', 'admin'] },
  { label: 'People', path: '/app/users', icon: <PeopleAltRoundedIcon />, roles: ['staff', 'admin'] },
  { label: 'Analytics', path: '/app/analytics', icon: <InsightsRoundedIcon />, roles: ['educator', 'staff', 'admin'] },
];

export function AppLayout({ children }: PropsWithChildren) {
  const location = useLocation();
  const navigate = useNavigate();
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const role = profile.data?.role ?? (localStorage.getItem('demo_role') as User['role'] | null) ?? 'admin';
  const name = profile.data?.full_name ?? 'Welcome';
  const notifications = useQuery({ queryKey: ['notifications', 'unread-count'], queryFn: () => getPage<{ is_read: boolean }>('/notifications', '', { limit: 50 }), retry: false });
  const unread = notifications.data?.items.filter((item) => !item.is_read).length ?? 0;
  const visibleNav = nav.filter((item) => !item.roles || item.roles.includes(role));

  const logout = () => {
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('demo_role');
    navigate('/login');
  };

  return (
    <Box className="app-shell">
      <aside className="sidebar">
        <Box className="brand-lockup">
          <Box className="brand-mark">R</Box>
          <Box><Typography className="brand-name">RAJ PCM AI</Typography><Typography className="brand-sub">CLASSES · LEARNING STUDIO</Typography></Box>
        </Box>
        <Box className="workspace-switcher"><Box className="workspace-avatar">RP</Box><Box sx={{ minWidth: 0, flex: 1 }}><Typography noWrap fontWeight={700}>RAJ PCM AI CLASSES</Typography><Typography noWrap variant="caption" color="text.secondary">Student workspace</Typography></Box><Typography color="text.secondary">⌄</Typography></Box>
        <Typography className="nav-label">WORKSPACE</Typography>
        <Stack gap={0.5} className="side-nav">
          {visibleNav.map((item) => <Button key={item.path} component={Link} to={item.path} className={location.pathname === item.path ? 'nav-item active' : 'nav-item'} startIcon={item.icon}>{item.label}</Button>)}
        </Stack>
        <Box sx={{ mt: 'auto' }}>
          <Divider sx={{ mb: 2 }} />
          <Button className="nav-item" startIcon={<NotificationsNoneRoundedIcon />} onClick={() => navigate('/app/notifications')}>Notifications {unread > 0 && <Chip label={unread} size="small" className="notification-count" />}</Button>
          <Button className="nav-item" startIcon={<LogoutRoundedIcon />} onClick={logout}>Sign out</Button>
        </Box>
      </aside>
      <Box component="main" className="main-area">
        <header className="topbar">
          <Box className="breadcrumbs"><Typography color="text.secondary">Workspace</Typography><Typography color="text.secondary">/</Typography><Typography fontWeight={700}>{nav.find((item) => item.path === location.pathname)?.label ?? 'Overview'}</Typography></Box>
          <Stack direction="row" gap={1.5} alignItems="center"><IconButton className="icon-button" onClick={() => navigate('/app/notifications')}><NotificationsNoneRoundedIcon /></IconButton>{role !== 'student' && <Button component={Link} to="/app/courses" variant="contained" startIcon={<AddRoundedIcon />} className="top-action">Create new</Button>}<Button component={Link} to="/app/profile" sx={{ minWidth: 0, p: 0, borderRadius: '50%' }} aria-label="Open profile"><Box className="profile-avatar">{name.split(' ').filter(Boolean).map((part) => part[0]).join('').slice(0, 2) || 'RC'}</Box></Button><Box sx={{ display: { xs: 'none', sm: 'block' } }}><Typography fontWeight={700} lineHeight={1.1}>{profile.data ? name : 'Welcome'}</Typography><Typography variant="caption" color="text.secondary" textTransform="capitalize">{role}</Typography></Box></Stack>
        </header>
        <Box className="page-content">{children}</Box>
      </Box>
    </Box>
  );
}
