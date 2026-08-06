import { PropsWithChildren } from 'react';
import { Link } from 'react-router-dom';
import { Box, Button, Container, Stack, Typography } from '@mui/material';
import ArrowForwardRoundedIcon from '@mui/icons-material/ArrowForwardRounded';
import CallRoundedIcon from '@mui/icons-material/CallRounded';
import EmailRoundedIcon from '@mui/icons-material/EmailRounded';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import { instituteName } from '../api/client';

const phone = '6361198195';
export const whatsappGeneral = `https://wa.me/91${phone}?text=Hello%20RAJ%20PCM%20AI%20CLASSES%2C%20I%20would%20like%20to%20know%20more%20about%20your%20courses.`;

export function PublicLayout({ children }: PropsWithChildren) {
  const signedIn = Boolean(localStorage.getItem('access_token'));

  return (
    <Box className="marketing-page">
      <Box className="announcement-bar"><Container maxWidth="lg"><Typography sx={{ fontSize: 12, fontWeight: 700, display: 'flex', alignItems: 'center', gap: 1 }}>Admissions open for 2026 batches — limited seats in every live cohort.</Typography><a href={`tel:+91${phone}`}>Talk to a counsellor <ArrowForwardRoundedIcon /></a></Container></Box>
      <Box component="nav" className="marketing-nav"><Container maxWidth="lg"><Stack direction="row" justifyContent="space-between" alignItems="center" py={1.7} gap={2}><Link to="/" className="public-brand"><Box className="home-mark">R</Box><Box><Typography>{instituteName}</Typography><small>PCM · AI LEARNING</small></Box></Link><Stack direction="row" gap={3} className="public-nav-links"><a href="/courses">Courses</a><Link to="/">Why us</Link><Link to="/">How it works</Link><a href="/#contact">Contact</a></Stack><Stack direction="row" gap={1}><Button component={Link} to={signedIn ? '/app/dashboard' : '/login'} className="login-link">{signedIn ? 'Dashboard' : 'Sign in'}</Button><Button component={Link} to="/courses" variant="contained" className="nav-cta">Explore now</Button></Stack></Stack></Container></Box>

      <Box className="public-layout-body">{children}</Box>

      <Box component="footer" className="public-footer"><Container maxWidth="lg"><Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" alignItems="center" gap={2} sx={{ width: '100%' }}><Box><Typography fontWeight={900}>{instituteName}</Typography><Typography>PCM coaching, live classes, and AI-enabled learning support.</Typography></Box><Stack direction="row" gap={2} flexWrap="wrap"><Button component="a" href={whatsappGeneral} target="_blank" rel="noreferrer" startIcon={<WhatsAppIcon />} sx={{ color: '#fff', fontSize: 12 }}>WhatsApp</Button><Button component="a" href={`tel:+91${phone}`} startIcon={<CallRoundedIcon />} sx={{ color: '#fff', fontSize: 12 }}>+91 {phone}</Button><Button component="a" href="mailto:rajnish.amca@gmail.com" startIcon={<EmailRoundedIcon />} sx={{ color: '#fff', fontSize: 12 }}>rajnish.amca@gmail.com</Button></Stack></Stack><Typography sx={{ mt: 2, pt: 2, borderTop: '1px solid #ffffff1a', textAlign: 'center' }}>© {new Date().getFullYear()} {instituteName}</Typography></Container></Box>
    </Box>
  );
}
