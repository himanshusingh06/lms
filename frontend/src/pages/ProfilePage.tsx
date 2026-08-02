import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Box, Button, Stack, TextField, Typography } from '@mui/material';
import { me, updateMe } from '../api/client';

export function ProfilePage() {
  const queryClient = useQueryClient();
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const [form, setForm] = useState({ full_name: '', email: '', mobile_number: '' });
  useEffect(() => { if (profile.data) setForm({ full_name: profile.data.full_name, email: profile.data.email, mobile_number: profile.data.mobile_number ?? '' }); }, [profile.data]);
  const save = useMutation({ mutationFn: () => updateMe(form), onSuccess: (data) => { queryClient.setQueryData(['me'], data); } });
  return <Stack spacing={3} sx={{ maxWidth: 780 }}><Box><Typography className="page-heading" variant="h4">Profile & preferences</Typography><Typography color="text.secondary">Your personal details and workspace identity.</Typography></Box>{save.isSuccess && <Alert severity="success">Profile updated successfully.</Alert>}<Box className="surface" sx={{ p: { xs: 2, md: 3 } }}><Stack direction="row" gap={2} alignItems="center" sx={{ mb: 3 }}><Box className="profile-avatar" sx={{ width: 58, height: 58, fontSize: 17 }}>{form.full_name.split(' ').map((part) => part[0]).join('').slice(0, 2)}</Box><Box><Typography variant="h6" fontWeight={800}>{form.full_name || 'Your profile'}</Typography><Typography color="text.secondary" textTransform="capitalize">{profile.data?.role ?? 'workspace member'}</Typography></Box></Stack><Stack gap={2}><TextField label="Full name" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} fullWidth /><TextField label="Email address" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} fullWidth /><TextField label="Mobile number" value={form.mobile_number} onChange={(e) => setForm({ ...form, mobile_number: e.target.value })} fullWidth /><Button onClick={() => save.mutate()} variant="contained" className="top-action" sx={{ alignSelf: 'flex-start' }} disabled={save.isPending}>Save changes</Button></Stack></Box></Stack>;
}
