import { useDeferredValue, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Alert, Box, Button, Chip, MenuItem, Stack, TextField, Typography } from '@mui/material';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import { getPage, me, type PaymentOrder } from '../api/client';

const counsellorPhone = '6361198195';

function daysUntil(dateStr?: string) {
  if (!dateStr) return Infinity;
  const target = new Date(dateStr + 'T00:00:00');
  const now = new Date();
  now.setHours(0, 0, 0, 0);
  return Math.round((target.getTime() - now.getTime()) / 86400000);
}

export function PaymentsPage() {
  const [status, setStatus] = useState('all');
  const [search, setSearch] = useState('');
  const delayed = useDeferredValue(search);
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const payments = useQuery({ queryKey: ['payments'], queryFn: () => getPage<PaymentOrder>('/payments', '', { limit: 100 }), retry: false });
  const rows = (payments.data?.items ?? []).filter((item) => (status === 'all' || item.status === status) && `${item.course_id} ${item.status}`.toLowerCase().includes(delayed.toLowerCase()));
  const isStudent = profile.data?.role === 'student';

  const upcomingDues = (payments.data?.items ?? []).filter((item) => item.status === 'pending' && daysUntil(item.due_date) <= 5 && daysUntil(item.due_date) >= 0);
  const blockedSoon = (payments.data?.items ?? []).filter((item) => (item.status === 'pending' || item.status === 'overdue') && daysUntil(item.due_date) < 0);

  const waPayMessage = (payment: PaymentOrder) => encodeURIComponent(
    `Hello RAJ PCM AI CLASSES, I need to complete my pending course fee of ₹${Number(payment.amount).toLocaleString('en-IN')} (installment ${payment.installment_number}, due ${payment.due_date}). Please help me pay and keep my access active.`
  );

  return <Stack spacing={3}>
    <Box><Typography className="page-heading" variant="h4">Payments & fees</Typography><Typography color="text.secondary">{isStudent ? 'Review your course payments, dues, and subscription status here.' : 'Live payment records and pending fee follow-up across the workspace.'}</Typography></Box>

    {isStudent && upcomingDues.length > 0 && <Alert severity="warning">You have {upcomingDues.length} fee due{upcomingDues.length > 1 ? 's' : ''} within the next 5 days. Pay on time to keep uninterrupted access.</Alert>}
    {isStudent && blockedSoon.length > 0 && <Alert severity="error">Your access to {blockedSoon.length} course{blockedSoon.length > 1 ? 's' : ''} will be blocked within 5 days. Contact a counsellor to clear your dues and avoid interruption.</Alert>}

    <Box className="surface" sx={{ p: 2.5 }}><Stack direction={{ xs: 'column', sm: 'row' }} gap={1}><input className="filter-input" placeholder="Search course or status" value={search} onChange={(event) => setSearch(event.target.value)} style={{ flex: 1 }} /><TextField select size="small" value={status} onChange={(event) => setStatus(event.target.value)} sx={{ minWidth: 150 }}><MenuItem value="all">All statuses</MenuItem><MenuItem value="paid">Paid</MenuItem><MenuItem value="pending">Pending</MenuItem><MenuItem value="overdue">Overdue</MenuItem></TextField></Stack></Box>

    <Box className="surface table-shell"><table className="modern-table"><thead><tr><th>Course reference</th><th>Installment</th><th>Amount</th><th>Due date</th><th>Status</th><th>Action</th></tr></thead><tbody>{rows.map((payment) => <tr key={payment.id}><td>{payment.course_id}</td><td>{payment.installment_number}</td><td>₹{Number(payment.amount).toLocaleString('en-IN')}</td><td>{payment.due_date}</td><td><span className={`tag ${payment.status === 'paid' || payment.status === 'late_paid' ? 'tag-green' : payment.status === 'overdue' ? 'tag-red' : 'tag-orange'}`}>{payment.status.replace('_', ' ')}</span></td><td>{isStudent && ['pending', 'overdue'].includes(payment.status) && <Button component="a" href={`https://wa.me/91${counsellorPhone}?text=${waPayMessage(payment)}`} target="_blank" rel="noreferrer" size="small" startIcon={<WhatsAppIcon />}>Pay via counsellor</Button>}{['paid', 'late_paid'].includes(payment.status) && <Chip label="Access active" size="small" className="tag tag-green" />}</td></tr>)}</tbody></table>{!rows.length && <Box className="empty-state">No payment records match this view.</Box>}</Box>
  </Stack>;
}
