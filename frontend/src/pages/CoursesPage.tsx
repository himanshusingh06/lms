import { useDeferredValue, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Box, Button, Grid, MenuItem, Pagination, Stack, TextField, Typography } from '@mui/material';
import AddRoundedIcon from '@mui/icons-material/AddRounded';
import ArrowForwardRoundedIcon from '@mui/icons-material/ArrowForwardRounded';
import EditRoundedIcon from '@mui/icons-material/EditRounded';
import ExploreRoundedIcon from '@mui/icons-material/ExploreRounded';
import { Link } from 'react-router-dom';
import { getPage, me, type Course } from '../api/client';

export function CoursesPage() {
  const [status, setStatus] = useState('all');
  const [search, setSearch] = useState('');
  const delayedSearch = useDeferredValue(search);
  const [page, setPage] = useState(1);
  const profile = useQuery({ queryKey: ['me'], queryFn: me, retry: false });
  const coursesQuery = useQuery({ queryKey: ['courses', delayedSearch, page], queryFn: () => getPage<Course>('/courses', delayedSearch, { limit: 12, offset: (page - 1) * 12 }), retry: false });
  const isStudent = profile.data?.role === 'student';
  const courses = (coursesQuery.data?.items ?? []).filter((course) => isStudent || status === 'all' || course.status === status);

  return <Stack spacing={3}>
    <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" gap={2}>
      <Box><Typography className="page-heading" variant="h4">{isStudent ? 'My enrolled courses' : 'Courses'}</Typography><Typography color="text.secondary">{isStudent ? 'Your currently unlocked programmes, classes, resources, and practice live here.' : 'Manage the learning catalog, enrolled cohorts, and course operations.'}</Typography></Box>
      {isStudent
        ? <Button component={Link} to="/courses" variant="contained" className="browse-courses-cta" startIcon={<ExploreRoundedIcon />} endIcon={<ArrowForwardRoundedIcon />}>Browse more courses</Button>
        : <Stack direction="row" gap={1}><Button component={Link} to="/app/courses/new" variant="contained" startIcon={<AddRoundedIcon />} className="top-action">Create course</Button></Stack>}
    </Stack>

    {!isStudent && <Box className="surface" sx={{ p: 2.5 }}><Stack direction={{ xs: 'column', sm: 'row' }} gap={1}><input className="filter-input" placeholder="Search courses" value={search} onChange={(event) => { setSearch(event.target.value); setPage(1); }} style={{ flex: 1 }} /><TextField select size="small" value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} sx={{ minWidth: 150 }}><MenuItem value="all">All status</MenuItem><MenuItem value="published">Published</MenuItem><MenuItem value="draft">Draft</MenuItem><MenuItem value="archived">Archived</MenuItem></TextField></Stack></Box>}

    {!courses.length
      ? <Box className="empty-state">{isStudent ? <><Typography fontWeight={800}>No enrolled courses yet.</Typography><Typography color="text.secondary" sx={{ my: 1 }}>Explore the catalogue and contact a counsellor to get enrolled.</Typography><Button component={Link} to="/courses" variant="contained" startIcon={<ExploreRoundedIcon />}>Browse available courses</Button></> : 'No courses match this view.'}</Box>
      : <Grid container spacing={2.5}>{courses.map((course) => <Grid item xs={12} md={6} lg={4} key={course.id}><Box className="course-card-modern"><Box className="course-cover"><Typography sx={{ opacity: .75, fontSize: 11, fontWeight: 800, letterSpacing: 1 }}>{course.code}</Typography><Typography variant="h6" fontWeight={800} sx={{ mt: 5, maxWidth: 210 }}>{course.name}</Typography></Box><Stack gap={1.5} sx={{ p: 1, pt: 2 }}><Stack direction="row" justifyContent="space-between"><span className={`tag ${isStudent ? 'tag-green' : course.status === 'published' ? 'tag-green' : 'tag-purple'}`}>{isStudent ? 'Enrolled' : course.status}</span><Typography variant="caption" color="text.secondary">{course.category}</Typography></Stack><Typography color="text.secondary" fontSize={13}>{course.description || 'Course workspace ready for schedules, attendance and assessment.'}</Typography><Stack direction="row" justifyContent="space-between" alignItems="center"><Button component={Link} to={isStudent ? `/app/courses/${course.id}` : `/app/courses/${course.id}`} size="small" endIcon={<ArrowForwardRoundedIcon />}>{isStudent ? 'Open workspace' : 'Open course'}</Button>{!isStudent && <Button component={Link} to={`/app/courses/edit/${course.id}`} size="small" startIcon={<EditRoundedIcon />}>Edit</Button>}</Stack></Stack></Box></Grid>)}</Grid>}
    {!isStudent && <Pagination count={Math.max(1, Math.ceil((coursesQuery.data?.total ?? 0) / 12))} page={page} onChange={(_, value) => setPage(value)} sx={{ alignSelf: 'center' }} />}
  </Stack>;
}
