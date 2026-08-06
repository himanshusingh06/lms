import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Alert, Box, Button, Chip, Container, Divider, Radio, Stack, Typography } from '@mui/material';
import ArrowBackRoundedIcon from '@mui/icons-material/ArrowBackRounded';
import CheckCircleRoundedIcon from '@mui/icons-material/CheckCircleRounded';
import GroupsRoundedIcon from '@mui/icons-material/GroupsRounded';
import LiveTvRoundedIcon from '@mui/icons-material/LiveTvRounded';
import SchoolRoundedIcon from '@mui/icons-material/SchoolRounded';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import { Link, useParams } from 'react-router-dom';
import { me, publicCourseDetail } from '../api/client';

const counsellorPhone = '6361198195';

function planAmount(plan: { scheme_type: string; total_amount: number; upfront_amount: number }) {
  return plan.scheme_type === 'installments' && plan.upfront_amount > 0 ? plan.upfront_amount : plan.total_amount;
}

export function PublicCourseDetailPage() {
  const { courseId } = useParams();
  const [selectedPlan, setSelectedPlan] = useState('');
  const courseDetail = useQuery({ queryKey: ['public-course', courseId], queryFn: () => publicCourseDetail(courseId!), enabled: Boolean(courseId) });
  const viewer = useQuery({ queryKey: ['me'], queryFn: me, retry: false, enabled: Boolean(localStorage.getItem('access_token')) });

  const detail = courseDetail.data;
  if (courseDetail.isLoading) return <Box className="catalog-loading">Loading course details…</Box>;
  if (!detail) return <Container sx={{ py: 8 }}><Alert severity="error">This course is unavailable right now.</Alert></Container>;
  const { course, fee_schemes: plans } = detail;
  const effectivePlan = selectedPlan || plans[0]?.id;
  const selected = plans.find((plan) => plan.id === effectivePlan) ?? plans[0];
  const payable = Math.max(0, Number(course.price) - Number(course.discount));
  const planAmountValue = selected ? planAmount(selected) : payable;
  const waMessage = encodeURIComponent(
    `Hello RAJ PCM AI CLASSES, I would like to enroll for the course "${course.name}" (${course.code}). ` +
    `I'm interested in the "${selected?.name ?? 'full course'}" fee plan at ₹${Number(planAmountValue).toLocaleString('en-IN')}. ` +
    `Please help me complete my enrollment. My name is ${viewer.data?.full_name ?? ''}.`
  );
  const waLink = `https://wa.me/91${counsellorPhone}?text=${waMessage}`;

  return (
    <Box className="course-detail-page">
      <Container maxWidth="lg" sx={{ py: { xs: 3, md: 5 } }}>
        <Button component={Link} to="/courses" startIcon={<ArrowBackRoundedIcon />} className="detail-back">All programmes</Button>
        <Box className="course-detail-hero">
          <Box className="course-detail-shape shape-one" /><Box className="course-detail-shape shape-two" />
          <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" gap={4} sx={{ position: 'relative', zIndex: 1 }}>
            <Box className="course-detail-copy">
              <Stack direction="row" gap={1} flexWrap="wrap"><Chip label={course.category} className="detail-chip" /><Chip label={course.class_level || 'Open batch'} className="detail-chip subtle" /></Stack>
              <Typography className="course-detail-title">{course.name}</Typography>
              <Typography className="course-detail-description">{course.description || 'A structured PCM programme for consistent learning, testing, and mentor feedback.'}</Typography>
              <Stack direction="row" gap={3} flexWrap="wrap" mt={3}><Box><Typography className="detail-stat">{detail.live_classes_per_week}x</Typography><Typography className="detail-stat-label">live classes / week</Typography></Box><Box><Typography className="detail-stat">{course.duration || '6 months'}</Typography><Typography className="detail-stat-label">program duration</Typography></Box><Box><Typography className="detail-stat">PCM</Typography><Typography className="detail-stat-label">core learning track</Typography></Box></Stack>
            </Box>
            <Box className="course-detail-price"><Typography className="detail-price-label">FULL COURSE FEE</Typography>{course.discount > 0 && <Typography className="detail-old-price">₹{Number(course.price).toLocaleString('en-IN')}</Typography>}<Typography className="detail-price">₹{payable.toLocaleString('en-IN')}</Typography><Typography>Flexible installment plans available</Typography></Box>
          </Stack>
        </Box>

        <Box className="detail-layout">
          <Stack spacing={3}>
            <Box className="detail-surface"><Typography variant="h5" fontWeight={900}>What you’ll get</Typography><Box className="outcomes-list">{detail.learning_outcomes.map((outcome) => <Box key={outcome}><CheckCircleRoundedIcon /><Typography>{outcome}</Typography></Box>)}</Box></Box>
            <Box className="detail-surface"><Typography variant="h5" fontWeight={900}>A high-accountability learning system</Typography><Box className="detail-benefits"><Box><LiveTvRoundedIcon /><Typography fontWeight={800}>Live + recorded</Typography><Typography color="text.secondary">Stay in sync even when you miss a class.</Typography></Box><Box><GroupsRoundedIcon /><Typography fontWeight={800}>Doubt support</Typography><Typography color="text.secondary">Ask, practice, and get mentor feedback.</Typography></Box><Box><SchoolRoundedIcon /><Typography fontWeight={800}>Test & revise</Typography><Typography color="text.secondary">Turn every chapter into measurable progress.</Typography></Box></Box></Box>
          </Stack>

          <Box className="checkout-card">
            <Typography className="checkout-eyebrow">JOIN THIS BATCH</Typography><Typography variant="h5" fontWeight={900}>Choose your fee plan</Typography><Typography color="text.secondary" fontSize={14}>Select a plan, then contact a counsellor to complete your enrollment.</Typography>
            <Stack gap={1.25} mt={2.5}>{plans.map((plan) => <Button key={plan.id} className={`fee-plan ${effectivePlan === plan.id ? 'selected' : ''}`} onClick={() => setSelectedPlan(plan.id)}><Radio checked={effectivePlan === plan.id} /><Box textAlign="left" sx={{ flex: 1 }}><Typography fontWeight={800}>{plan.name}</Typography><Typography variant="caption" color="text.secondary">{plan.scheme_type === 'installments' ? `${plan.installment_count} installments · then every ${plan.interval_days} days` : 'One payment · complete course access'}</Typography></Box><Typography fontWeight={900}>₹{Number(planAmount(plan)).toLocaleString('en-IN')}</Typography></Button>)}</Stack>
            <Divider sx={{ my: 2.5 }} />
            {viewer.data && viewer.data.role !== 'student' ? <Alert severity="info">Please sign in with a student account to enroll in this programme.</Alert> : <Button component="a" href={waLink} target="_blank" rel="noreferrer" fullWidth size="large" variant="contained" className="phonepe-button" startIcon={<WhatsAppIcon />} disabled={!selected}>Contact a counsellor to enroll</Button>}
            <Typography className="checkout-note">A counsellor will reach out on WhatsApp with your course and plan details to confirm your enrollment and fee payment.</Typography>
          </Box>
        </Box>
      </Container>
</Box>
  );
}
