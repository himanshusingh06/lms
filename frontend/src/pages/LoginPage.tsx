import { FormEvent, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { Alert, Box, Button, Container, Divider, Paper, Stack, TextField, Typography } from '@mui/material';
import LoginIcon from '@mui/icons-material/Login';
import { login } from '../api/client';

export function LoginPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const courseId = searchParams.get('course');
  const [email, setEmail] = useState('student@rajcoach.in');
  const [password, setPassword] = useState('Password123!');
  const [error, setError] = useState('');

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    try {
      await login(email, password);
      navigate(courseId ? `/courses/${courseId}` : '/app/dashboard');
    } catch {
      setError('Invalid email or password');
    }
  };

  const openDemo = (role: 'admin' | 'staff' | 'educator' | 'student') => {
    localStorage.setItem('access_token', 'demo-token');
    localStorage.setItem('demo_role', role);
    navigate(courseId ? `/courses/${courseId}` : '/app/dashboard');
  };

return (
    <Box sx={{ minHeight: '70vh', display: 'grid', placeItems: 'center', py: 6 }}>
      <Container maxWidth="md">
      <Paper sx={{ p: { xs: 3, md: 6 }, borderRadius: 5, border: '1px solid #e7ebf1', boxShadow: '0 24px 70px #33415510' }}>
        <Stack spacing={3} component="form" onSubmit={submit}>
          <Typography variant="h4" sx={{ fontFamily: 'Plus Jakarta Sans', fontWeight: 800 }}>Welcome back</Typography>
          <Typography color="text.secondary">{courseId ? 'Sign in to select your course fee plan and continue to enrollment.' : 'Sign in to continue to your learning workspace.'}</Typography>
          {error && <Alert severity="error">{error}</Alert>}
          <TextField label="Email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} fullWidth required />
          <TextField label="Password" type="password" value={password} onChange={(event) => setPassword(event.target.value)} fullWidth required />
          <Button type="submit" variant="contained" size="large" startIcon={<LoginIcon />}>
            Login
          </Button>
          <Box>
            <Button component={Link} to={courseId ? `/register?course=${courseId}` : '/register'}>Create student account</Button>
            <Button component={Link} to="/">Back home</Button>
          </Box>
          {searchParams.get('registered') && <Alert severity="success">Account created. Sign in to continue with your enrollment.</Alert>}
          <Alert severity="info">Demo users: admin@rajcoach.in, staff@rajcoach.in, educator@rajcoach.in, student@rajcoach.in. Password: Password123!</Alert>
          <Divider />
          <Typography fontWeight={700}>Preview a role-scoped workspace</Typography>
          <Stack direction="row" gap={1} flexWrap="wrap">
            {(['admin', 'staff', 'educator', 'student'] as const).map((role) => <Button key={role} variant="outlined" onClick={() => openDemo(role)} sx={{ textTransform: 'capitalize' }}>{role}</Button>)}
          </Stack>
        </Stack>
      </Paper>
      </Container>
    </Box>
  );
}
