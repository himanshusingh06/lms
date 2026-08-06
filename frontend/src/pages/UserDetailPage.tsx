import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, Grid, MenuItem, Stack, Tab, Tabs, TextField, Typography } from '@mui/material';
import ArrowBackRoundedIcon from '@mui/icons-material/ArrowBackRounded';
import BlockRoundedIcon from '@mui/icons-material/BlockRounded';
import EditRoundedIcon from '@mui/icons-material/EditRounded';
import LockOpenRoundedIcon from '@mui/icons-material/LockOpenRounded';
import SaveRoundedIcon from '@mui/icons-material/SaveRounded';
import { Link, useParams } from 'react-router-dom';
import { blockEnrollmentAccess, blockUserAccount, getPage, setEnrollmentAccess, updateStudentProfile, userDetail, type Course } from '../api/client';

const profileFields: Array<{ key: string; label: string; type: string }> = [
  ['full_name', 'Full Name', 'text'],
  ['mobile_number', 'Mobile Number', 'text'],
  ['email', 'Email', 'email'],
  ['date_of_birth', 'Date of Birth', 'date'],
  ['gender', 'Gender', 'text'],
  ['class_level', 'Class', 'text'],
  ['school_name', 'School Name', 'text'],
  ['parent_name', 'Parent Name', 'text'],
  ['parent_contact_number', 'Parent Contact Number', 'text'],
  ['address', 'Address', 'text'],
  ['city', 'City', 'text'],
  ['state', 'State', 'text'],
  ['pincode', 'Pincode', 'text'],
].map(([key, label, type]) => ({ key, label, type }));

export function UserDetailPage() {
  const { userId } = useParams();
  const queryClient = useQueryClient();
  const [tab, setTab] = useState(0);
  const [editOpen, setEditOpen] = useState(false);
  const [accessOpen, setAccessOpen] = useState(false);
  const [blockOpen, setBlockOpen] = useState(false);
  const [blockReason, setBlockReason] = useState('');
  const [accessCourseId, setAccessCourseId] = useState('');
  const [accessSchemeId, setAccessSchemeId] = useState('');
  const [accessDays, setAccessDays] = useState('30');
  const [accessActive, setAccessActive] = useState(true);
  const [profileForm, setProfileForm] = useState<Record<string, string>>({});

  const detail = useQuery({ queryKey: ['user-detail-page', userId], queryFn: () => userDetail(userId!), enabled: Boolean(userId), retry: false });
  const coursesQuery = useQuery({ queryKey: ['all-courses-admin'], queryFn: () => getPage<Course>('/courses', '', { limit: 100 }), retry: false });

  useEffect(() => {
    if (detail.data) {
      const sp = detail.data.student_profile ?? {};
      setProfileForm({
        full_name: detail.data.user.full_name ?? '',
        email: detail.data.user.email ?? '',
        mobile_number: detail.data.user.mobile_number ?? '',
        date_of_birth: sp.date_of_birth ?? '',
        gender: sp.gender ?? '',
        class_level: sp.class_level ?? '',
        school_name: sp.school_name ?? '',
        parent_name: sp.parent_name ?? '',
        parent_contact_number: sp.parent_contact_number ?? '',
        address: sp.address ?? '',
        city: sp.city ?? '',
        state: sp.state ?? '',
        pincode: sp.pincode ?? '',
      });
    }
  }, [detail.data]);

  const saveProfile = useMutation({
    mutationFn: () => updateStudentProfile(userId!, profileForm),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['user-detail-page', userId] }); setEditOpen(false); },
  });

  const grantAccess = useMutation({
    mutationFn: () => setEnrollmentAccess(userId!, accessCourseId, { fee_scheme_id: accessSchemeId || undefined, access_days: Number(accessDays) || 30, is_active: accessActive }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['user-detail-page', userId] }); setAccessOpen(false); setAccessSchemeId(''); },
  });

  const blockCourse = useMutation({
    mutationFn: (enrollmentId: string) => blockEnrollmentAccess(userId!, accessCourseId, { is_active: false, reason: blockReason }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['user-detail-page', userId] }); setBlockReason(''); },
  });

  const blockAccount = useMutation({
    mutationFn: () => blockUserAccount(userId!, { reason: blockReason, blocked: true }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['user-detail-page', userId] }); setBlockOpen(false); setBlockReason(''); },
  });

  const unblockAccount = useMutation({
    mutationFn: () => blockUserAccount(userId!, { reason: '', blocked: false }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['user-detail-page', userId] }),
  });

  if (!detail.data) return <Typography>Loading user profile…</Typography>;
  const { user, student_profile, enrolled_courses = [], payments = [], analytics } = detail.data;
  const isStudent = user.role === 'student';
  const availableCourses = coursesQuery.data?.items ?? [];

  return <Stack spacing={3}>
    <Button component={Link} to="/app/users" startIcon={<ArrowBackRoundedIcon />} sx={{ alignSelf: 'flex-start' }}>Back to people</Button>
    <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" gap={2}>
      <Box><Typography className="page-heading" variant="h4">{user.full_name}</Typography><Typography color="text.secondary">{user.email} · {user.role}</Typography>{user.suspended_reason && <Alert severity="error" sx={{ mt: 1 }}>Account suspended: {user.suspended_reason}</Alert>}</Box>
      {isStudent && <Stack direction="row" gap={1} flexWrap="wrap">
        {user.is_active
          ? <Button variant="outlined" color="error" startIcon={<BlockRoundedIcon />} onClick={() => { setBlockReason(''); setBlockOpen(true); }}>Suspend account</Button>
          : <Button variant="contained" color="success" startIcon={<LockOpenRoundedIcon />} onClick={() => unblockAccount.mutate()}>Restore account</Button>}
      </Stack>}
    </Stack>

    <Box className="surface" sx={{ p: 2.5 }}>
      <Tabs value={tab} onChange={(_, value) => setTab(value)} sx={{ mb: 2 }}><Tab label="Profile" /><Tab label="Courses & access" /><Tab label="Payments" /></Tabs>

      {tab === 0 && (<Box>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}><Typography fontWeight={900}>Student profile</Typography>{isStudent && <Button variant="outlined" startIcon={<EditRoundedIcon />} onClick={() => setEditOpen(true)}>Edit details</Button>}</Stack>
        <Grid container spacing={2}>
          {profileFields.map((field) => <Grid item xs={12} sm={6} md={4} key={field.key}><Box sx={{ border: '1px solid #e7ebf1', borderRadius: 2, p: 1.5 }}><Typography fontSize={11} fontWeight={800} color="text.secondary" textTransform="uppercase">{field.label}</Typography><Typography fontWeight={700}>{profileForm[field.key] || '—'}</Typography></Box></Grid>)}
        </Grid>
        <Stack direction="row" gap={2} sx={{ mt: 2 }}><Typography><strong>Account:</strong> <span className={`tag ${user.is_active ? 'tag-green' : 'tag-red'}`}>{user.is_active ? 'Active' : 'Suspended'}</span></Typography></Stack>
      </Box>)}

      {tab === 1 && (<Box>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}><Typography fontWeight={900}>Enrolled courses & access</Typography>{isStudent && <Button variant="contained" className="top-action" onClick={() => { setAccessCourseId(''); setAccessSchemeId(''); setAccessDays('30'); setAccessActive(true); setAccessOpen(true); }}>Grant course access</Button>}</Stack>
        {enrolled_courses.length ? enrolled_courses.map((item: any) => <Box className="data-row" key={item.enrollment.id} sx={{ flexWrap: 'wrap' }}><Box sx={{ flex: 1, minWidth: 200 }}><Typography fontWeight={800}>{item.course.name}</Typography><Typography className="section-sub">{item.course.code} · {item.fee_scheme?.name ?? 'No plan'}</Typography></Box><Typography fontSize={13}>Access till {item.enrollment.access_until || '—'}</Typography><span className={`tag ${item.enrollment.is_active ? 'tag-green' : 'tag-red'}`}>{item.enrollment.is_active ? 'Active' : 'Blocked'}</span>{item.enrollment.blocked_reason && <Typography fontSize={12} color="error">{item.enrollment.blocked_reason}</Typography>}<Stack direction="row" gap={1}><Button size="small" onClick={() => { setAccessCourseId(item.course.id); setAccessSchemeId(item.enrollment.fee_scheme_id ?? ''); setAccessDays('30'); setAccessActive(true); setAccessOpen(true); }}>Manage access</Button><Button size="small" color="error" onClick={() => { setAccessCourseId(item.course.id); setBlockReason(''); blockCourse.mutate(item.enrollment.id); }}>Block course</Button></Stack></Box>) : <Box className="empty-state">No course access has been granted yet.</Box>}
      </Box>)}

      {tab === 2 && (<Box>
        <Stack direction="row" gap={3} sx={{ mb: 2 }}><Box><Typography className="metric-value">{analytics.paid_amount ?? 0}</Typography><Typography className="section-sub">Total paid</Typography></Box><Box><Typography className="metric-value">{analytics.pending_dues ?? 0}</Typography><Typography className="section-sub">Pending dues</Typography></Box><Box><Typography className="metric-value">{analytics.attendance_percent ?? 0}%</Typography><Typography className="section-sub">Attendance</Typography></Box></Stack>
        {payments.length ? payments.map((payment: any) => <Box className="data-row" key={payment.id}><Typography sx={{ flex: 1 }}>Installment {payment.installment_number} · due {payment.due_date}</Typography><Typography fontWeight={800}>₹{payment.amount}</Typography><span className="tag tag-purple">{payment.status.replace('_', ' ')}</span></Box>) : <Box className="empty-state">No payment records apply to this user.</Box>}
      </Box>)}
    </Box>

    {/* Edit profile dialog */}
    <Dialog open={editOpen} onClose={() => setEditOpen(false)} fullWidth maxWidth="md"><DialogTitle>Edit student details</DialogTitle><DialogContent><Grid container spacing={2} sx={{ mt: 0.5 }}>{profileFields.map((field) => <Grid item xs={12} sm={6} md={4} key={field.key}><TextField label={field.label} type={field.type} value={profileForm[field.key] ?? ''} onChange={(e) => setProfileForm({ ...profileForm, [field.key]: e.target.value })} fullWidth InputLabelProps={field.type === 'date' ? { shrink: true } : undefined} /></Grid>)}</Grid></DialogContent><DialogActions><Button onClick={() => setEditOpen(false)}>Cancel</Button><Button variant="contained" startIcon={<SaveRoundedIcon />} onClick={() => saveProfile.mutate()} disabled={saveProfile.isPending}>Save changes</Button></DialogActions></Dialog>

    {/* Grant access dialog */}
<Dialog open={accessOpen} onClose={() => setAccessOpen(false)} fullWidth maxWidth="sm"><DialogTitle>Manage course access</DialogTitle><DialogContent><Stack gap={2} sx={{ mt: 1 }}><TextField select label="Course" value={accessCourseId} onChange={(e) => { setAccessCourseId(e.target.value); setAccessSchemeId(''); }} fullWidth><MenuItem value="">Select course</MenuItem>{availableCourses.map((course) => <MenuItem key={course.id} value={course.id}>{course.name}</MenuItem>)}</TextField><TextField label="Access days (per payment)" type="number" value={accessDays} onChange={(e) => setAccessDays(e.target.value)} fullWidth /><TextField select label="Status" value={accessActive ? 'active' : 'blocked'} onChange={(e) => setAccessActive(e.target.value === 'active')} fullWidth><MenuItem value="active">Active</MenuItem><MenuItem value="blocked">Blocked</MenuItem></TextField></Stack></DialogContent><DialogActions><Button onClick={() => setAccessOpen(false)}>Cancel</Button><Button variant="contained" onClick={() => grantAccess.mutate()} disabled={!accessCourseId || grantAccess.isPending}>Save access</Button></DialogActions></Dialog>

    {/* Suspend account dialog */}
<Dialog open={blockOpen} onClose={() => setBlockOpen(false)} fullWidth maxWidth="sm"><DialogTitle>Suspend account</DialogTitle><DialogContent><TextField label="Reason for suspension (shown to user)" value={blockReason} onChange={(e) => setBlockReason(e.target.value)} multiline minRows={3} fullWidth sx={{ mt: 1 }} /></DialogContent><DialogActions><Button onClick={() => setBlockOpen(false)}>Cancel</Button><Button variant="contained" color="error" onClick={() => blockAccount.mutate()} disabled={!blockReason || blockAccount.isPending}>Suspend account</Button></DialogActions></Dialog>
  </Stack>;
}
