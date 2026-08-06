# Course LMS Overhaul - Task List

## Backend
- [ ] 1. Add block fields to Enrollment model (blocked_reason, blocked_at) + StudentProfile display fields
- [ ] 2. Create new Alembic migration for new columns + fee-scheme backfill for existing courses
- [ ] 3. Update schemas (Enrollment/access, admin block, course detail with fee schemes)
- [ ] 4. Add admin endpoints: course fee-schemes CRUD, enrollment access grant/block, course detail
- [ ] 5. Update payments service for subscription access logic + late-payment messaging
- [ ] 6. Update auth.py for full student profile CRUD + block account with reason

## Frontend - API client
- [ ] 7. Add new API functions to client.ts

## Frontend - Pages
- [ ] 8. HomePage: 3 distinct sliders, WhatsApp, style refresh
- [ ] 9. New CourseFormPage (create/edit full form with fees + delete)
- [ ] 10. CoursesPage: fix student filtering/layout, highlight browse button
- [ ] 11. PublicCourseDetailPage: WhatsApp counselor contact
- [ ] 12. PublicCoursesPage: shared layout
- [ ] 13. LoginPage/RegisterPage: keep header/footer intact
- [ ] 14. PaymentsPage: WhatsApp instead of PhonePe
- [ ] 15. UserDetailPage: full student CRUD + block/unblock course + account
- [ ] 16. UsersPage: extend actions
- [ ] 17. New shared PublicLayout + router wiring
- [ ] 18. Update styles.css

## Verification
- [ ] 19. Run backend + frontend build/typecheck
