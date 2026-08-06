import { createBrowserRouter, Navigate } from 'react-router-dom';
import type React from 'react';
import { AppLayout } from '../layouts/AppLayout';
import { PublicLayout } from '../layouts/PublicLayout';
import { HomePage } from '../pages/HomePage';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { DashboardPage } from '../pages/DashboardPage';
import { CoursesPage } from '../pages/CoursesPage';
import { PaymentsPage } from '../pages/PaymentsPage';
import { SchedulePage } from '../pages/SchedulePage';
import { UsersPage } from '../pages/UsersPage';
import { SimpleResourcePage } from '../pages/SimpleResourcePage';
import { ProfilePage } from '../pages/ProfilePage';
import { CourseDetailPage } from '../pages/CourseDetailPage';
import { CourseFormPage } from '../pages/CourseFormPage';
import { AnalyticsPage } from '../pages/AnalyticsPage';
import { AttendancePage } from '../pages/AttendancePage';
import { NotificationsPage } from '../pages/NotificationsPage';
import { UserDetailPage } from '../pages/UserDetailPage';
import { PublicCoursesPage } from '../pages/PublicCoursesPage';
import { PublicCourseDetailPage } from '../pages/PublicCourseDetailPage';

function Protected({ children }: { children: React.ReactNode }) {
  return localStorage.getItem('access_token') ? <>{children}</> : <Navigate to="/login" replace />;
}

export const router = createBrowserRouter([
  { path: '/', element: <HomePage /> },
  { path: '/courses', element: <PublicLayout><PublicCoursesPage /></PublicLayout> },
  { path: '/courses/:courseId', element: <PublicLayout><PublicCourseDetailPage /></PublicLayout> },
  { path: '/login', element: <PublicLayout><LoginPage /></PublicLayout> },
  { path: '/register', element: <PublicLayout><RegisterPage /></PublicLayout> },
  {
    path: '/app/payments',
    element: (
      <Protected>
        <AppLayout>
          <PaymentsPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app',
    element: (
      <Protected>
        <AppLayout />
      </Protected>
    ),
    children: [],
  },
  {
    path: '/app/dashboard',
    element: (
      <Protected>
        <AppLayout>
          <DashboardPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/courses',
    element: (
      <Protected>
        <AppLayout>
          <CoursesPage />
        </AppLayout>
      </Protected>
    ),
  },
{
    path: '/app/courses/new',
    element: (
      <Protected>
        <AppLayout>
          <CourseFormPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/courses/edit/:courseId',
    element: (
      <Protected>
        <AppLayout>
          <CourseFormPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/courses/:courseId',
    element: (
      <Protected>
        <AppLayout>
          <CourseDetailPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/profile',
    element: (
      <Protected>
        <AppLayout>
          <ProfilePage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/schedule',
    element: (
      <Protected>
        <AppLayout>
          <SchedulePage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/attendance',
    element: (
      <Protected>
        <AppLayout>
          <AttendancePage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/notifications',
    element: (
      <Protected>
        <AppLayout>
          <NotificationsPage />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/assignments',
    element: (
      <Protected>
        <AppLayout>
          <SimpleResourcePage title="Assignments" path="/assignments" primary="title" secondary="description" />
        </AppLayout>
      </Protected>
    ),
  },
  {
    path: '/app/users',
    element: (
      <Protected>
        <AppLayout>
          <UsersPage />
        </AppLayout>
      </Protected>
    ),
  },
  { path: '/app/users/:userId', element: <Protected><AppLayout><UserDetailPage /></AppLayout></Protected> },
  {
    path: '/app/analytics',
    element: (
      <Protected>
        <AppLayout>
          <AnalyticsPage />
        </AppLayout>
      </Protected>
    ),
  },
]);
