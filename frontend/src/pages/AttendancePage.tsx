import { useMemo, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Box, Button, Dialog, DialogActions, DialogContent, DialogTitle, MenuItem, Stack, TextField, Typography } from '@mui/material';
import PlayCircleOutlineRoundedIcon from '@mui/icons-material/PlayCircleOutlineRounded';
import { getPage, me, saveScheduleAttendance, scheduleAttendance, type Schedule } from '../api/client';

export function AttendancePage() {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [changes, setChanges] = useState<Record<string, string>>({});
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const isStudent = profile.data?.role === 'student';
  const schedules = useQuery({ queryKey: ['attendance-schedules'], queryFn: () => getPage<Schedule>('/schedules', '', { limit: 100 }), retry: false });
  const attendance = useQuery({ queryKey: ['attendance'], queryFn: () => getPage<any>('/attendance', '', { limit: 100 }), enabled: isStudent, retry: false });
  const roster = useQuery({ queryKey: ['session-roster', selectedId], queryFn: () => scheduleAttendance(selectedId!), enabled: Boolean(selectedId) && !isStudent, retry: false });
  const save = useMutation({ mutationFn: () => saveScheduleAttendance(selectedId!, roster.data.rows.map((row: any) => ({ student_id: row.student.id, status: changes[row.student.id] ?? row.status ?? 'present' }))), onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['session-roster', selectedId] }); queryClient.invalidateQueries({ queryKey: ['attendance'] }); setSelectedId(null); setChanges({}); } });
  const statusBySchedule = useMemo(() => new Map((attendance.data?.items ?? []).map((row: any) => [row.schedule_id, row.status])), [attendance.data]);
  const rows = schedules.data?.items ?? [];
  return <Stack spacing={3}>
    <Box><Typography className="page-heading" variant="h4">Schedule & attendance</Typography><Typography color="text.secondary">{isStudent ? 'Your course timetable and verified attendance, in one place.' : 'Select a scheduled class or test to view its roster and save attendance.'}</Typography></Box>
    <Box className="surface" sx={{ p: { xs: 1.5, md: 2.5 } }}>
      {!rows.length && <Box className="empty-state">No scheduled sessions are available yet.</Box>}
      <Stack gap={1.25}>{rows.map((item) => { const status = statusBySchedule.get(item.id); return <Box key={item.id} className="data-row" sx={{ py: 2, alignItems: 'center', flexWrap: 'wrap' }}><PlayCircleOutlineRoundedIcon color="primary" /><Box sx={{ flex: 1, minWidth: 220 }}><Typography fontWeight={800}>{item.topic}</Typography><Typography className="section-sub">{item.scheduled_date} · {item.start_time}–{item.end_time}</Typography><Stack direction="row" gap={.75} sx={{ mt: .8 }}><span className="tag tag-purple">{item.session_type?.replace('_', ' ') ?? 'Session'}</span>{item.agenda && <span className="tag tag-orange">{item.agenda}</span>}</Stack></Box>{isStudent ? <Stack direction="row" gap={1} alignItems="center"><span className={`tag ${status === 'present' ? 'tag-green' : status === 'absent' ? 'tag-red' : 'tag-orange'}`}>{status ?? 'Not available'}</span>{item.meeting_link && item.status !== 'completed' && <Button component="a" href={item.meeting_link} target="_blank" rel="noreferrer" size="small" variant="outlined">Join class</Button>}</Stack> : <Button variant="outlined" size="small" onClick={() => setSelectedId(item.id)}>Open attendance</Button>}</Box>;})}</Stack>
    </Box>
    <Dialog open={Boolean(selectedId)} onClose={() => setSelectedId(null)} fullWidth maxWidth="md"><DialogTitle>{roster.data?.schedule?.topic ?? 'Session'} · attendance</DialogTitle><DialogContent><Typography className="section-sub" sx={{ mb: 2 }}>Every enrolled student starts as Present. Change only the learners who need a different status, then save the complete roster.</Typography><Box className="table-shell"><table className="modern-table"><thead><tr><th>Student</th><th>Email</th><th>Status</th></tr></thead><tbody>{(roster.data?.rows ?? []).map((row: any) => <tr key={row.student.id}><td><Typography fontWeight={700}>{row.student.full_name}</Typography></td><td>{row.student.email}</td><td><TextField select size="small" value={changes[row.student.id] ?? row.status ?? 'present'} onChange={(event) => setChanges((current) => ({ ...current, [row.student.id]: event.target.value }))} sx={{ minWidth: 130 }}><MenuItem value="present">Present</MenuItem><MenuItem value="absent">Absent</MenuItem><MenuItem value="late">Late</MenuItem><MenuItem value="excused">Excused</MenuItem></TextField></td></tr>)}</tbody></table></Box></DialogContent><DialogActions><Button onClick={() => setSelectedId(null)}>Cancel</Button><Button variant="contained" onClick={() => save.mutate()} disabled={save.isPending || !roster.data}>Save attendance</Button></DialogActions></Dialog>
  </Stack>;
}
