import { useDeferredValue, useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Box, Button, Chip, Container, Stack, Typography } from '@mui/material';
import ArrowForwardRoundedIcon from '@mui/icons-material/ArrowForwardRounded';
import SearchRoundedIcon from '@mui/icons-material/SearchRounded';
import WhatsAppIcon from '@mui/icons-material/WhatsApp';
import { Link } from 'react-router-dom';
import { publicCourses } from '../api/client';

const whatsapp = 'https://wa.me/916361198195?text=Hello%20RAJ%20PCM%20AI%20CLASSES%2C%20I%20need%20help%20choosing%20a%20course.';

export function PublicCoursesPage() {
  const [search, setSearch] = useState('');
  const delayedSearch = useDeferredValue(search);
  const courses = useQuery({ queryKey: ['public-courses', delayedSearch], queryFn: () => publicCourses(delayedSearch) });

  return (
    <Box className="catalog-page">
      <Box className="catalog-hero">
        <Container maxWidth="lg">
          <Stack direction={{ xs: 'column', md: 'row' }} justifyContent="space-between" gap={3} alignItems={{ md: 'end' }}>
            <Box>
              <Typography className="eyebrow-light">COURSE CATALOGUE</Typography>
              <Typography className="catalog-title">Learn for the exam that matters.</Typography>
              <Typography className="catalog-copy">Choose a focused PCM programme, review the fee plans, and reserve your learning seat online.</Typography>
            </Box>
            <Button component={Link} to="/" variant="outlined" color="inherit">Back to home</Button>
          </Stack>
        </Container>
      </Box>

      <Container maxWidth="lg" sx={{ py: { xs: 5, md: 8 } }}>
        <Box className="catalog-search">
          <SearchRoundedIcon />
          <input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Search by course, class, or goal" aria-label="Search available courses" />
        </Box>
        <Stack direction="row" justifyContent="space-between" alignItems="center" mt={4} mb={2} flexWrap="wrap" gap={1}>
          <Typography fontWeight={800}>{courses.data?.total ?? 0} programmes available</Typography>
          <Typography variant="body2" color="text.secondary">Live classes · Practice · AI-powered revision</Typography>
        </Stack>
        <Box className="catalog-grid">
          {(courses.data?.items ?? []).map((course, index) => {
            const payable = Math.max(0, Number(course.price) - Number(course.discount));
            return (
              <Box className={`catalog-card catalog-card-${index % 4}`} key={course.id}>
                <Box className="catalog-card-top">
                  <Typography className="catalog-card-code">{course.code}</Typography>
                  <Chip label={course.class_level || 'Open batch'} size="small" />
                </Box>
                <Box>
                  <Typography className="catalog-card-category">{course.category}</Typography>
                  <Typography variant="h5" fontWeight={900}>{course.name}</Typography>
                  <Typography className="catalog-card-description">{course.description || 'A complete, mentor-led learning programme.'}</Typography>
                </Box>
                <Stack direction="row" alignItems="end" justifyContent="space-between" gap={1} mt="auto">
                  <Box>
                    {course.discount > 0 && <Typography className="old-price">₹{Number(course.price).toLocaleString('en-IN')}</Typography>}
                    <Typography className="course-price">₹{payable.toLocaleString('en-IN')}</Typography>
                  </Box>
                  <Button component={Link} to={`/courses/${course.id}`} variant="contained" endIcon={<ArrowForwardRoundedIcon />}>View details</Button>
                </Stack>
              </Box>
            );
          })}
        </Box>
        {!courses.isLoading && !courses.data?.items.length && <Box className="empty-state">No courses match that search. Try a broader term or chat with us.</Box>}
        <Box className="catalog-help">
          <Box><Typography variant="h5" fontWeight={900}>Not sure where to start?</Typography><Typography>Tell us your class and exam goal—we’ll guide you to the right batch.</Typography></Box>
          <Button component="a" href={whatsapp} target="_blank" rel="noreferrer" variant="contained" startIcon={<WhatsAppIcon />}>Ask on WhatsApp</Button>
        </Box>
      </Container>
    </Box>
  );
}
