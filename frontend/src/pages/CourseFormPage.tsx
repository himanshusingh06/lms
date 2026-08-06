import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Alert, Box, Button, Divider, Grid, MenuItem, Stack, TextField, Typography } from '@mui/material';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import ArrowBackRoundedIcon from '@mui/icons-material/ArrowBackRounded';
import DeleteOutlineRoundedIcon from '@mui/icons-material/DeleteOutlineRounded';
import SaveRoundedIcon from '@mui/icons-material/SaveRounded';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { createCourse, createFeeScheme, courseEditDetail, deleteCourse, deleteFeeScheme, updateCourse, updateFeeScheme } from '../api/client';

type SchemeForm = {
  id?: string;
  name: string;
  scheme_type: 'one_time' | 'installments' | 'subscription';
  total_amount: string;
  upfront_amount: string;
  installment_count: string;
  interval_days: string;
  grace_days: string;
  access_days_per_payment: string;
  is_active: boolean;
};

const blankScheme = (): SchemeForm => ({
  name: '',
  scheme_type: 'one_time',
  total_amount: '0',
  upfront_amount: '0',
  installment_count: '1',
  interval_days: '30',
  grace_days: '3',
  access_days_per_payment: '30',
  is_active: true,
});

export function CourseFormPage() {
  const { courseId } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const isEdit = Boolean(courseId);
  const [form, setForm] = useState({ name: '', code: '', category: '', description: '', price: '0', discount: '0', status: 'draft', duration: '', start_date: '', end_date: '', class_level: '', thumbnail_url: '' });
  const [schemes, setSchemes] = useState<SchemeForm[]>([]);
  const [saved, setSaved] = useState(false);
  const [error, setError] = useState('');

  const editDetail = useQuery({ queryKey: ['course-edit', courseId], queryFn: () => courseEditDetail(courseId!), enabled: isEdit, retry: false });

  useEffect(() => {
    if (editDetail.data) {
      const c = editDetail.data.course;
      setForm({
        name: c.name, code: c.code, category: c.category, description: c.description ?? '',
        price: String(c.price), discount: String(c.discount), status: c.status, duration: c.duration ?? '',
        start_date: c.start_date ?? '', end_date: c.end_date ?? '', class_level: c.class_level ?? '', thumbnail_url: c.thumbnail_url ?? '',
      });
      setSchemes(editDetail.data.fee_schemes.map((s) => ({
        id: s.id, name: s.name, scheme_type: s.scheme_type, total_amount: String(s.total_amount),
        upfront_amount: String(s.upfront_amount), installment_count: String(s.installment_count),
        interval_days: String(s.interval_days), grace_days: String(s.grace_days), access_days_per_payment: String(s.access_days_per_payment), is_active: s.is_active,
      })));
    }
  }, [editDetail.data]);

  const saveCourse = useMutation({
    mutationFn: async () => {
      const payload = {
        name: form.name, code: form.code, category: form.category, description: form.description,
        price: Number(form.price) || 0, discount: Number(form.discount) || 0, status: form.status,
        duration: form.duration || null, start_date: form.start_date || null, end_date: form.end_date || null,
        class_level: form.class_level || null, thumbnail_url: form.thumbnail_url || null,
      };
      const course = isEdit ? await updateCourse(courseId!, payload) : await createCourse(payload);
      const sc = course.id;
      for (const scheme of schemes) {
        const schemePayload = {
          course_id: sc, name: scheme.name, scheme_type: scheme.scheme_type, total_amount: Number(scheme.total_amount) || 0,
          upfront_amount: Number(scheme.upfront_amount) || 0, installment_count: Number(scheme.installment_count) || 1,
          interval_days: Number(scheme.interval_days) || 30, grace_days: Number(scheme.grace_days) || 3,
          access_days_per_payment: Number(scheme.access_days_per_payment) || 30, is_active: scheme.is_active,
        };
        if (scheme.id) await updateFeeScheme(scheme.id, schemePayload);
        else await createFeeScheme(schemePayload);
      }
      return course;
    },
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['courses'] }); queryClient.invalidateQueries({ queryKey: ['public-courses'] }); setSaved(true); setTimeout(() => navigate('/app/courses'), 900); },
    onError: () => setError('Could not save course. Please check required fields and fee plans.'),
  });

  const removeCourse = useMutation({
    mutationFn: () => deleteCourse(courseId!),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['courses'] }); navigate('/app/courses'); },
  });

  const setScheme = (index: number, patch: Partial<SchemeForm>) => setSchemes((list) => list.map((item, i) => (i === index ? { ...item, ...patch } : item)));
  const payable = Math.max(0, (Number(form.price) || 0) - (Number(form.discount) || 0));

  return (
    <Stack spacing={3} sx={{ maxWidth: 1080 }}>
      <Button component={Link} to="/app/courses" startIcon={<ArrowBackRoundedIcon />} sx={{ alignSelf: 'flex-start' }}>Back to courses</Button>
      <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" gap={2}>
        <Box>
          <Typography className="page-heading" variant="h4">{isEdit ? 'Edit course' : 'Create a new course'}</Typography>
          <Typography color="text.secondary">Configure the course, pricing & discount, and fee plans in one place.</Typography>
        </Box>
        {isEdit && <Button variant="outlined" color="error" startIcon={<DeleteOutlineRoundedIcon />} onClick={() => { if (window.confirm('Delete this course permanently?')) removeCourse.mutate(); }}>Delete course</Button>}
      </Stack>

      {saved && <Alert severity="success">Course saved successfully. Redirecting…</Alert>}
      {error && <Alert severity="error">{error}</Alert>}

      <Box className="surface" sx={{ p: { xs: 2, md: 3 } }}>
        <Typography fontWeight={900} sx={{ mb: 2 }}>Course details</Typography>
        <Grid container spacing={2}>
          <Grid item xs={12} md={8}><TextField label="Course name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} fullWidth required /></Grid>
          <Grid item xs={12} md={4}><TextField label="Course code" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} fullWidth required /></Grid>
          <Grid item xs={12} md={6}><TextField label="Category" value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} fullWidth required /></Grid>
          <Grid item xs={12} md={6}><TextField label="Class / batch level" value={form.class_level} onChange={(e) => setForm({ ...form, class_level: e.target.value })} fullWidth /></Grid>
          <Grid item xs={12}><TextField label="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} multiline minRows={3} fullWidth /></Grid>
          <Grid item xs={12} md={6}><TextField label="Duration (e.g. 6 months)" value={form.duration} onChange={(e) => setForm({ ...form, duration: e.target.value })} fullWidth /></Grid>
          <Grid item xs={12} md={6}><TextField label="Thumbnail URL" value={form.thumbnail_url} onChange={(e) => setForm({ ...form, thumbnail_url: e.target.value })} fullWidth /></Grid>
          <Grid item xs={12} md={6}><TextField label="Start date" type="date" value={form.start_date} onChange={(e) => setForm({ ...form, start_date: e.target.value })} fullWidth InputLabelProps={{ shrink: true }} /></Grid>
          <Grid item xs={12} md={6}><TextField label="End date" type="date" value={form.end_date} onChange={(e) => setForm({ ...form, end_date: e.target.value })} fullWidth InputLabelProps={{ shrink: true }} /></Grid>
          <Grid item xs={12} md={6}><TextField select label="Status" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} fullWidth><MenuItem value="draft">Draft</MenuItem><MenuItem value="published">Published</MenuItem><MenuItem value="archived">Archived</MenuItem></TextField></Grid>
        </Grid>
      </Box>

      <Box className="surface" sx={{ p: { xs: 2, md: 3 } }}>
        <Typography fontWeight={900} sx={{ mb: 0.5 }}>Pricing & discount</Typography>
        <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>The deducted price is what students see after applying the discount.</Typography>
        <Grid container spacing={2}>
          <Grid item xs={12} md={4}><TextField label="Full price (₹)" type="number" value={form.price} onChange={(e) => setForm({ ...form, price: e.target.value })} fullWidth /></Grid>
          <Grid item xs={12} md={4}><TextField label="Discount (₹)" type="number" value={form.discount} onChange={(e) => setForm({ ...form, discount: e.target.value })} fullWidth /></Grid>
          <Grid item xs={12} md={4}><Box sx={{ border: '1px solid #e7ebf1', borderRadius: 2, p: 2, height: '100%', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}><Typography color="text.secondary" fontSize={12} fontWeight={700}>DEDUCTED PRICE</Typography><Typography className="metric-value">₹{payable.toLocaleString('en-IN')}</Typography></Box></Grid>
        </Grid>
      </Box>

      <Box className="surface" sx={{ p: { xs: 2, md: 3 } }}>
        <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 2 }}>
          <Box><Typography fontWeight={900}>Fee plans</Typography><Typography variant="body2" color="text.secondary">One-time, installment, or subscription payment options.</Typography></Box>
          <Button variant="outlined" startIcon={<AddRoundedIcon />} onClick={() => setSchemes((list) => [...list, blankScheme()])}>Add plan</Button>
        </Stack>
        {schemes.length === 0 && <Box className="empty-state">No fee plans added yet. Add a one-time or installment plan.</Box>}
        <Stack gap={2}>
          {schemes.map((scheme, index) => (
            <Box key={index} sx={{ border: '1px solid #e7ebf1', borderRadius: 2, p: 2 }}>
              <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 1.5 }}>
                <TextField label="Plan name" value={scheme.name} onChange={(e) => setScheme(index, { name: e.target.value })} size="small" sx={{ maxWidth: 300 }} />
                <Button size="small" color="error" startIcon={<DeleteOutlineRoundedIcon />} onClick={() => { if (scheme.id) deleteFeeScheme(scheme.id); setSchemes((list) => list.filter((_, i) => i !== index)); }}>Remove</Button>
              </Stack>
              <Grid container spacing={1.5}>
                <Grid item xs={12} md={4}><TextField select label="Type" size="small" value={scheme.scheme_type} onChange={(e) => setScheme(index, { scheme_type: e.target.value as SchemeForm['scheme_type'] })} fullWidth><MenuItem value="one_time">One-time</MenuItem><MenuItem value="installments">Installments</MenuItem><MenuItem value="subscription">Subscription</MenuItem></TextField></Grid>
                <Grid item xs={6} md={4}><TextField label="Total amount" type="number" size="small" value={scheme.total_amount} onChange={(e) => setScheme(index, { total_amount: e.target.value })} fullWidth /></Grid>
                <Grid item xs={6} md={4}><TextField label="Upfront amount" type="number" size="small" value={scheme.upfront_amount} onChange={(e) => setScheme(index, { upfront_amount: e.target.value })} fullWidth /></Grid>
                <Grid item xs={6} md={3}><TextField label="Installments" type="number" size="small" value={scheme.installment_count} onChange={(e) => setScheme(index, { installment_count: e.target.value })} fullWidth /></Grid>
                <Grid item xs={6} md={3}><TextField label="Interval days" type="number" size="small" value={scheme.interval_days} onChange={(e) => setScheme(index, { interval_days: e.target.value })} fullWidth /></Grid>
                <Grid item xs={6} md={3}><TextField label="Grace days" type="number" size="small" value={scheme.grace_days} onChange={(e) => setScheme(index, { grace_days: e.target.value })} fullWidth /></Grid>
                <Grid item xs={6} md={3}><TextField label="Access days / payment" type="number" size="small" value={scheme.access_days_per_payment} onChange={(e) => setScheme(index, { access_days_per_payment: e.target.value })} fullWidth /></Grid>
              </Grid>
            </Box>
          ))}
        </Stack>
        <Divider sx={{ my: 2 }} />
        <Button variant="contained" className="top-action" startIcon={<SaveRoundedIcon />} onClick={() => saveCourse.mutate()} disabled={!form.name || !form.code || !form.category || saveCourse.isPending}>{isEdit ? 'Save changes' : 'Create course'}</Button>
      </Box>
    </Stack>
  );
}
