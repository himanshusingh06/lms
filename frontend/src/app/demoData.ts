export const demoCourses = [
  { id: 'c1', title: 'JEE Advanced · Physics', code: 'PHY-2026', students: 184, progress: 72, educator: 'Nisha Sharma', color: '#635bff', next: 'Rotational Motion · Today, 6:00 PM' },
  { id: 'c2', title: 'NEET Biology Sprint', code: 'BIO-2026', students: 126, progress: 58, educator: 'Arjun Rao', color: '#18b894', next: 'Human Physiology · Tomorrow, 5:30 PM' },
  { id: 'c3', title: 'Foundation Mathematics', code: 'MAT-2026', students: 96, progress: 84, educator: 'Meera Joshi', color: '#f0a229', next: 'Quadratic Equations · Wed, 7:00 PM' },
];
export const demoUsers = [
  { id: 'u1', name: 'Aarav Mehta', email: 'aarav.mehta@gmail.com', role: 'student', course: 'JEE Advanced', status: 'Active', attendance: 92, due: '₹4,500', avatar: 'AM' },
  { id: 'u2', name: 'Diya Kapoor', email: 'diya.kapoor@gmail.com', role: 'student', course: 'NEET Biology', status: 'Payment due', attendance: 86, due: '₹6,000', avatar: 'DK' },
  { id: 'u3', name: 'Nisha Sharma', email: 'nisha@rajcoach.in', role: 'educator', course: 'Physics', status: 'Active', attendance: 98, due: '—', avatar: 'NS' },
  { id: 'u4', name: 'Kabir Singh', email: 'kabir.singh@gmail.com', role: 'student', course: 'Foundation Math', status: 'Active', attendance: 78, due: '₹3,250', avatar: 'KS' },
  { id: 'u5', name: 'Riya Iyer', email: 'riya.iyer@gmail.com', role: 'student', course: 'JEE Advanced', status: 'Overdue', attendance: 64, due: '₹4,500', avatar: 'RI' },
  { id: 'u6', name: 'Arjun Rao', email: 'arjun@rajcoach.in', role: 'educator', course: 'Biology', status: 'Active', attendance: 96, due: '—', avatar: 'AR' },
];
export const demoSchedule = [
  { day: 'Mon', date: '02', month: 'Sep', title: 'Rotational Motion · Live class', type: 'Live class', time: '6:00 PM – 7:30 PM', course: 'JEE Advanced · Physics', color: '#635bff' },
  { day: 'Tue', date: '03', month: 'Sep', title: 'Human Physiology · Test', type: 'Class test', time: '5:30 PM – 6:30 PM', course: 'NEET Biology Sprint', color: '#18b894' },
  { day: 'Wed', date: '04', month: 'Sep', title: 'Quadratic Equations', type: 'Live class', time: '7:00 PM – 8:30 PM', course: 'Foundation Mathematics', color: '#f0a229' },
  { day: 'Thu', date: '05', month: 'Sep', title: 'Doubt solving room', type: 'Optional', time: '6:00 PM – 7:00 PM', course: 'All courses', color: '#e78caa' },
];
export const demoPayments = [
  { id: 'RC-2041', student: 'Aarav Mehta', course: 'JEE Advanced · Physics', amount: '₹4,500', due: '05 Sep 2026', status: 'Due in 3 days', statusTone: 'orange', installment: '03 / 06' },
  { id: 'RC-2034', student: 'Riya Iyer', course: 'JEE Advanced · Physics', amount: '₹4,500', due: '28 Aug 2026', status: 'Overdue', statusTone: 'red', installment: '02 / 06' },
  { id: 'RC-2027', student: 'Kabir Singh', course: 'Foundation Mathematics', amount: '₹3,250', due: '18 Sep 2026', status: 'Upcoming', statusTone: 'purple', installment: '04 / 06' },
  { id: 'RC-2019', student: 'Diya Kapoor', course: 'NEET Biology Sprint', amount: '₹6,000', due: '15 Aug 2026', status: 'Paid', statusTone: 'green', installment: '02 / 04' },
];
