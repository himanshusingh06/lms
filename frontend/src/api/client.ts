import axios from 'axios';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? 'http://localhost:8001/api/v1',
});

export const instituteName = import.meta.env.VITE_INSTITUTE_NAME ?? 'RAJ PCM AI CLASSES';

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export type Page<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};

export type User = {
  id: string;
  full_name: string;
  email: string;
  role: 'student' | 'educator' | 'staff' | 'admin';
  is_active: boolean;
  mobile_number?: string | null;
  is_verified?: boolean;
};

export type Course = {
  id: string;
  name: string;
  code: string;
  category: string;
  description?: string;
  thumbnail_url?: string | null;
  banner_url?: string | null;
  duration?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  price: number;
  discount: number;
  status: string;
  class_level?: string;
  educator_id?: string | null;
  created_at?: string;
};

export type FeeScheme = {
  id: string;
  course_id: string;
  name: string;
  scheme_type: 'one_time' | 'installments' | 'subscription';
  total_amount: number;
  upfront_amount: number;
  installment_count: number;
  interval_days: number;
  grace_days: number;
  access_days_per_payment: number;
  is_active: boolean;
};

export type PublicCourseDetail = {
  course: Course;
  fee_schemes: FeeScheme[];
  learning_outcomes: string[];
  live_classes_per_week: number;
};

export type StudentProfile = {
  date_of_birth?: string | null;
  gender?: string | null;
  class_level?: string | null;
  school_name?: string | null;
  parent_name?: string | null;
  parent_contact_number?: string | null;
  address?: string | null;
  city?: string | null;
  state?: string | null;
  pincode?: string | null;
};

export type UserDetail = User & {
  student_profile?: StudentProfile | null;
  suspended_reason?: string | null;
};

export type Enrollment = {
  id: string;
  course_id: string;
  progress_percent: number;
  is_active: boolean;
  access_until?: string | null;
  payment_state: string;
  fee_scheme_id?: string | null;
  blocked_reason?: string | null;
  blocked_at?: string | null;
};

export type UserDetailResponse = {
  user: UserDetail;
  student_profile?: StudentProfile | null;
  enrolled_courses: Array<{
    enrollment: Enrollment;
    course: Course;
    fee_scheme?: FeeScheme | null;
  }>;
  payments: PaymentOrder[];
  analytics: {
    enrolled_courses: number;
    attendance_percent: number;
    paid_amount: number;
    pending_dues: number;
  };
};

export type CourseEditDetail = {
  course: Course;
  fee_schemes: FeeScheme[];
};

export type PaymentOrder = {
  id: string;
  course_id: string;
  fee_scheme_id: string;
  installment_number: number;
  amount: number;
  due_date: string;
  status: 'pending' | 'paid' | 'failed' | 'late_paid' | 'overdue';
  payment_url?: string;
};

export type Assignment = {
  id: string;
  course_id: string;
  title: string;
  description?: string;
  due_at?: string;
  max_marks: number;
  assignment_link?: string | null;
  submission_link?: string | null;
  start_at?: string | null;
  end_at?: string | null;
};

export type Schedule = {
  id: string;
  course_id: string;
  topic: string;
  scheduled_date: string;
  day: string;
  start_time: string;
  end_time: string;
  meeting_link?: string;
  recording_link?: string;
  status: string;
  session_type?: string;
  agenda?: string | null;
  resource_link?: string | null;
};

export function isSessionJoinable(session: Pick<Schedule, 'scheduled_date' | 'start_time' | 'end_time' | 'status' | 'meeting_link'>) {
  if (!session.meeting_link || session.status === 'completed' || session.status === 'cancelled') return false;
  const start = new Date(`${session.scheduled_date}T${session.start_time}:00`);
  const end = new Date(`${session.scheduled_date}T${session.end_time}:00`);
  const now = new Date();
  return now >= start && now <= end;
}

export type Announcement = {
  id: string;
  course_id?: string;
  title: string;
  body: string;
  created_at: string;
};

export type DashboardData = {
  role: User['role'];
  metrics: Record<string, number>;
  courses: Course[];
  assignments: Assignment[];
  payments: PaymentOrder[];
  schedules: Schedule[];
  attendance_summary: Record<string, number>;
  announcements: Announcement[];
  certificates: string[];
};

export async function login(email: string, password: string) {
  const { data } = await api.post('/auth/login', { email, password });
  localStorage.setItem('access_token', data.access_token);
  localStorage.setItem('refresh_token', data.refresh_token);
  return data;
}

export async function me() {
  const { data } = await api.get<User>('/auth/me');
  return data;
}

export async function updateMe(payload: Partial<Pick<User, 'full_name' | 'email' | 'mobile_number'>>) {
  const { data } = await api.put<User>('/auth/me', payload);
  return data;
}

export async function updateInternalUser(userId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<User>(`/auth/users/${userId}`, payload);
  return data;
}

export async function userDetail(userId: string) {
  const { data } = await api.get(`/users/${userId}/detail`);
  return data;
}

export async function getPage<T>(path: string, search = '', params: Record<string, string | number | boolean | undefined> = {}) {
  const { data } = await api.get<Page<T>>(path, { params: { search, ...params } });
  return data;
}

export async function publicCourses(search = '') {
  const { data } = await api.get<Page<Course>>('/public/courses', { params: { search } });
  return data;
}

export async function publicCourseDetail(courseId: string) {
  const { data } = await api.get<PublicCourseDetail>(`/public/courses/${courseId}`);
  return data;
}

export async function dashboard() {
  const { data } = await api.get<DashboardData>('/dashboard');
  return data;
}

export async function startPayment(courseId: string, feeSchemeId: string) {
  const { data } = await api.post<PaymentOrder>('/payments/start', { course_id: courseId, fee_scheme_id: feeSchemeId });
  return data;
}

export async function startInstallmentPayment(courseId: string, feeSchemeId: string, installmentNumber: number) {
  const { data } = await api.post<PaymentOrder>('/payments/start', { course_id: courseId, fee_scheme_id: feeSchemeId, installment_number: installmentNumber });
  return data;
}

export async function verifyPayment(orderId: string) {
  const { data } = await api.post<PaymentOrder>('/payments/verify', { order_id: orderId });
  return data;
}

export async function enrollCourse(courseId: string) {
  const { data } = await api.post('/enrollments', null, { params: { course_id: courseId } });
  return data;
}

export async function createCourse(payload: Record<string, unknown>) {
  const { data } = await api.post<Course>('/courses', payload);
  return data;
}

export async function updateCourse(courseId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<Course>(`/courses/${courseId}`, payload);
  return data;
}

export async function deleteCourse(courseId: string) {
  const { data } = await api.delete(`/courses/${courseId}`);
  return data;
}

export async function createSchedule(payload: Record<string, unknown>) {
  const { data } = await api.post<Schedule>('/schedules', payload);
  return data;
}

export async function updateSchedule(scheduleId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<Schedule>(`/schedules/${scheduleId}`, payload);
  return data;
}

export async function deleteSchedule(scheduleId: string) {
  await api.delete(`/schedules/${scheduleId}`);
}

export async function createAssignment(payload: Record<string, unknown>) {
  const { data } = await api.post<Assignment>('/assignments', payload);
  return data;
}

export async function updateAssignment(assignmentId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<Assignment>(`/assignments/${assignmentId}`, payload);
  return data;
}

export async function gradeSubmission(submissionId: string, payload: Record<string, unknown>) {
  const { data } = await api.put(`/submissions/${submissionId}/grade`, payload);
  return data;
}

export async function courseWorkspace(courseId: string) {
  const { data } = await api.get(`/courses/${courseId}/workspace`);
  return data;
}

export async function assignmentGradebook(assignmentId: string) {
  const { data } = await api.get(`/assignments/${assignmentId}/gradebook`);
  return data;
}

export async function saveAssignmentGrades(assignmentId: string, records: Array<Record<string, unknown>>) {
  const { data } = await api.put(`/assignments/${assignmentId}/grades`, { records });
  return data;
}

export async function scheduleAttendance(scheduleId: string) {
  const { data } = await api.get(`/schedules/${scheduleId}/attendance`);
  return data;
}

export async function saveScheduleAttendance(scheduleId: string, records: Array<Record<string, unknown>>) {
  const { data } = await api.put(`/schedules/${scheduleId}/attendance`, { records });
  return data;
}

export async function assignCourseEducator(courseId: string, educatorId: string) {
  const { data } = await api.post(`/courses/${courseId}/educators`, null, { params: { educator_id: educatorId } });
  return data;
}

export async function removeCourseEducator(courseId: string, educatorId: string) {
  await api.delete(`/courses/${courseId}/educators/${educatorId}`);
}

export async function analyticsOverview() {
  const { data } = await api.get<Record<string, number>>('/analytics/overview');
  return data;
}

export async function upsertAttendance(payload: Record<string, unknown>) {
  const { data } = await api.post('/attendance', payload);
  return data;
}

export async function createInternalUser(payload: Record<string, unknown>) {
  const { data } = await api.post<User>('/auth/users', payload);
  return data;
}

export async function courseEditDetail(courseId: string) {
  const { data } = await api.get<CourseEditDetail>(`/courses/${courseId}/detail`);
  return data;
}

export async function createFeeScheme(payload: Record<string, unknown>) {
  const { data } = await api.post<FeeScheme>('/fee-schemes', payload);
  return data;
}

export async function updateFeeScheme(schemeId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<FeeScheme>(`/fee-schemes/${schemeId}`, payload);
  return data;
}

export async function deleteFeeScheme(schemeId: string) {
  await api.delete(`/fee-schemes/${schemeId}`);
}

export async function setEnrollmentAccess(userId: string, courseId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<Enrollment>(`/users/${userId}/enrollments/${courseId}/access`, payload);
  return data;
}

export async function blockEnrollmentAccess(userId: string, courseId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<Enrollment>(`/users/${userId}/enrollments/${courseId}/block`, payload);
  return data;
}

export async function updateStudentProfile(userId: string, payload: Record<string, unknown>) {
  const { data } = await api.put<UserDetail>(`/auth/users/${userId}/student-profile`, payload);
  return data;
}

export async function blockUserAccount(userId: string, payload: { reason: string; blocked: boolean }) {
  const { data } = await api.put<UserDetail>(`/auth/users/${userId}/block`, payload);
  return data;
}
