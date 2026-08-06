import { FormEvent, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Button, Container, Paper, Stack, TextField, Typography } from '@mui/material';
import Grid2 from '@mui/material/Grid2';
import PersonAddIcon from '@mui/icons-material/PersonAdd';
import { api } from '../api/client';

const fields = [
  ['full_name', 'Full Name'],
  ['email', 'Email'],
  ['mobile_number', 'Mobile Number'],
  ['date_of_birth', 'Date of Birth'],
  ['gender', 'Gender'],
  ['class_level', 'Class'],
  ['school_name', 'School Name'],
  ['parent_name', 'Parent Name'],
  ['parent_contact_number', 'Parent Contact Number'],
  ['address', 'Address'],
  ['city', 'City'],
  ['state', 'State'],
  ['pincode', 'Pincode'],
];

export function RegisterPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const courseId = searchParams.get('course');
  const [form, setForm] = useState<Record<string, string>>({ password: '', confirm_password: '' });
  const [error, setError] = useState('');

  const update = (key: string, value: string) => setForm((current) => ({ ...current, [key]: value }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    try {
      await api.post('/auth/register/student', form);
      navigate(courseId ? `/login?course=${courseId}&registered=1` : '/login?registered=1');
    } catch {
      setError('Registration failed. Check required fields and try again.');
    }
  };

return (
    <Container maxWidth="md" sx={{ py: 5 }}>
      <Paper sx={{ p: 4 }}>
        <Stack spacing={3} component="form" onSubmit={submit}>
          <Typography variant="h4">Create your student account</Typography>
          <Typography color="text.secondary">{courseId ? 'Create your account first. You’ll return to your course to select a fee plan and enroll.' : 'Register once to browse, enroll, and access your courses.'}</Typography>
          {error && <Alert severity="error">{error}</Alert>}
          <Grid2 container spacing={2}>
            {fields.map(([key, label]) => (
              <Grid2 key={key} size={{ xs: 12, sm: key === 'address' ? 12 : 6 }}>
                <TextField
                  label={label}
                  type={key === 'date_of_birth' ? 'date' : key === 'email' ? 'email' : 'text'}
                  value={form[key] ?? ''}
                  onChange={(event) => update(key, event.target.value)}
                  required={['full_name', 'email', 'mobile_number'].includes(key)}
                  fullWidth
                  InputLabelProps={key === 'date_of_birth' ? { shrink: true } : undefined}
                />
              </Grid2>
            ))}
            <Grid2 size={{ xs: 12, sm: 6 }}>
              <TextField label="Password" type="password" value={form.password} onChange={(event) => update('password', event.target.value)} fullWidth required />
            </Grid2>
            <Grid2 size={{ xs: 12, sm: 6 }}>
              <TextField label="Confirm Password" type="password" value={form.confirm_password} onChange={(event) => update('confirm_password', event.target.value)} fullWidth required />
            </Grid2>
          </Grid2>
          <Stack direction="row" spacing={2}>
            <Button type="submit" variant="contained" startIcon={<PersonAddIcon />}>Register</Button>
            <Button component={Link} to={courseId ? `/login?course=${courseId}` : '/login'}>Login</Button>
          </Stack>
        </Stack>
      </Paper>
    </Container>
  );
}
