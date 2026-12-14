# Project requirements

The owner's specification for the platform. See the README for current limitations.

# 2. PROJECT OVERVIEW

Project Name: RDWSA — Rangpur Division Students' Welfare Association

Project Type: Full-Stack Association Management and Alumni Networking Platform.

The platform will serve:

- Current student members.
- Alumni members.
- Association administrators.
- Executive committee members.
- General public visitors.

The platform should provide:

1. A professional public website.
2. A searchable alumni directory.
3. Secure member accounts.
4. Invitation-based registration.
5. Member profile management.
6. Private member contact information with privacy controls.
7. A comprehensive administration dashboard.
8. Manual and bulk member management.
9. News and event management.
10. Role-based administrative permissions.
11. Notifications and audit logs.
12. A scalable architecture for future features.

The application must be suitable for real-world association use.

---

# 3. FINAL TECHNOLOGY STACK

Use the following technologies. Do not replace them with an unrelated framework.

## Frontend

- HTML5
- CSS3
- Vanilla JavaScript (ES6+)
- Fetch API for backend communication
- Responsive design
- Reusable JavaScript modules
- Lucide Icons or another consistent icon library

Keep frontend and backend completely separate.

Do not use React, Next.js, Vue, Angular, or another frontend framework unless absolutely required by a documented technical limitation.

## Backend

- Python 3.12+
- FastAPI
- Uvicorn
- SQLAlchemy 2.x
- Pydantic
- Alembic for database migrations
- Pytest for testing
- Python logging

## Database and Authentication

- Supabase PostgreSQL
- Supabase Auth
- Supabase Storage

Use PostgreSQL as the primary relational database.

Use Supabase Auth for authentication and account management.

Use secure server-side verification of Supabase access tokens.

## Hosting

- Frontend: Vercel
- Backend: Render
- Database: Supabase
- Source Code: GitHub

## Other Libraries

Use appropriate maintained libraries where needed:

- pandas / openpyxl for Excel and CSV processing.
- python-multipart for file uploads.
- email validation utilities.
- Secure token generation and password/token hashing libraries.
- HTTPX for integration testing.
- Appropriate email provider integration.

Pin compatible dependency versions in requirements.txt.

---

# 4. COMPLETE PROJECT FOLDER STRUCTURE

Create a clean, modular, maintainable project structure.

RDWSA/
│
├── frontend/
│   ├── index.html
│   ├── about.html
│   ├── alumni.html
│   ├── committee.html
│   ├── news.html
│   ├── events.html
│   ├── contact.html
│   ├── login.html
│   ├── register.html
│   │
│   ├── member/
│   │   ├── dashboard.html
│   │   ├── directory.html
│   │   ├── profile.html
│   │   ├── edit-profile.html
│   │   ├── privacy-settings.html
│   │   ├── notifications.html
│   │   └── membership-card.html
│   │
│   ├── admin/
│   │   ├── dashboard.html
│   │   ├── members.html
│   │   ├── add-member.html
│   │   ├── edit-member.html
│   │   ├── import-members.html
│   │   ├── invitations.html
│   │   ├── users.html
│   │   ├── roles.html
│   │   ├── news.html
│   │   ├── events.html
│   │   ├── committees.html
│   │   ├── finance.html
│   │   └── audit-logs.html
│   │
│   ├── assets/
│   │   ├── css/
│   │   │   ├── style.css
│   │   │   ├── responsive.css
│   │   │   ├── auth.css
│   │   │   ├── dashboard.css
│   │   │   └── admin.css
│   │   │
│   │   ├── js/
│   │   │   ├── config.js
│   │   │   ├── api.js
│   │   │   ├── auth.js
│   │   │   ├── common.js
│   │   │   ├── validation.js
│   │   │   ├── public/
│   │   │   ├── member/
│   │   │   └── admin/
│   │   │
│   │   ├── images/
│   │   └── icons/
│   │
│   └── vercel.json
│
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   │
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── routers/
│   │   ├── services/
│   │   ├── dependencies/
│   │   ├── utils/
│   │   └── tests/
│   │
│   ├── requirements.txt
│   ├── .env.example
│   ├── .gitignore
│   └── Dockerfile
│
├── database/
│   ├── migrations/
│   ├── seed_data/
│   ├── schema.sql
│   ├── indexes.sql
│   └── policies.sql
│
├── docs/
│   ├── project-requirements.md
│   ├── database-design.md
│   ├── api-documentation.md
│   ├── security-guide.md
│   └── deployment-guide.md
│
├── .gitignore
└── README.md

You may add additional folders when technically necessary, but preserve the modular separation of frontend, backend, database, tests, and documentation.

---

# 5. DESIGN AND USER EXPERIENCE

Create a modern, elegant, professional, trustworthy, and responsive interface.

The design should represent a student welfare and alumni association, not a generic corporate admin template.

## Design Direction

- Clean and modern layout.
- Professional typography.
- Consistent spacing.
- Attractive navigation.
- Proper visual hierarchy.
- Professional cards.
- Subtle shadows.
- Smooth but restrained transitions.
- Accessible colors and contrast.
- Responsive mobile navigation.
- Consistent buttons, forms, tables, and modals.
- Light and dark mode support where practical.

Suggested visual direction:

- Primary color: Deep Teal (#056374).
- Secondary color: Navy or dark blue.
- Background: Light neutral.
- Accent: Subtle gold or complementary color.
- Use a consistent design system throughout the application.

Do not use excessive gradients, unnecessary animations, random colors, or cluttered layouts.

The public website should look attractive and welcoming.

The member dashboard should be clean and easy to navigate.

The admin dashboard should prioritize functionality, readability, and efficient management.

Do not use fake statistics or fake association data. Use clearly identified seed/demo data only in development mode.

---

# 6. PUBLIC WEBSITE

Create the following pages.

## 6.1 Home Page

Include:

- Professional navigation bar.
- Association logo placeholder.
- Hero section.
- Association introduction.
- Mission and vision.
- Important statistics from actual database records.
- Featured executive committee.
- Latest news.
- Upcoming events.
- Alumni highlights.
- Call-to-action for members.
- Footer with contact and social links.

## 6.2 About Us

Include:

- Association history.
- Mission.
- Vision.
- Objectives.
- Activities.
- Organizational information.

Use editable content rather than hardcoding all information.

## 6.3 Alumni Directory

Public visitors may view basic alumni information:

- Name.
- University.
- Department.
- Batch.
- Graduation year.
- Profession.
- Organization, if publicly visible.
- Profile photo, if publicly visible.

Implement search and filters by:

- Name.
- University.
- Department.
- Batch.
- Profession.
- Organization.

IMPORTANT:

Public visitors must NEVER receive private contact information through API responses, HTML, JavaScript, hidden fields, or client-side data.

## 6.4 Executive Committee

Display:

- Current committee.
- Member name.
- Designation.
- Photo.
- Term.
- Publicly approved information.

Allow administrators to manage current and previous committees.

## 6.5 News and Events

Display published news and upcoming events.

Visitors should be able to view:

- News title.
- Image.
- Description.
- Publication date.
- Event date.
- Location.
- Event details.

Only authorized administrators may publish or modify content.

## 6.6 Contact Page

Include:

- Association contact information.
- Contact form.
- Social media links.
- Location information.

Validate and securely process contact form submissions.

---

# 7. USER ACCOUNTS AND AUTHENTICATION

Use Supabase Auth.

Implement:

- Login.
- Logout.
- Email verification.
- Password reset.
- Secure session handling.
- Access token verification.
- Protected routes.
- Account status validation.

Do not implement unrestricted public registration.

Registration must be invitation-based.

## Account and Membership Design

Every person must have only ONE account.

Do not create separate accounts for Student and Alumni.

Use separate fields for:

- Account status.
- Membership category.
- Membership status.
- Administrative roles.

Examples:

Membership category:
- student
- alumni

Membership status:
- active
- inactive
- suspended
- pending_verification

Account status:
- active
- disabled

Administrative roles:
- super_admin
- membership_manager
- content_manager
- finance_manager
- member

A student who graduates should be able to change their membership category to Alumni without creating another account.

Only authorized administrators may change official membership status.

---

# 8. INVITATION-BASED REGISTRATION SYSTEM

This is one of the most important features.

Implement a secure invitation system with two methods:

1. Unique invitation link.
2. Unique invitation code.

## Invitation Requirements

Each invitation must:

- Be associated with an existing member record.
- Be associated with one exact email address.
- Have a unique cryptographically secure token.
- Store only a secure hash of the invitation token/code.
- Have an expiry date.
- Be revocable by authorized administrators.
- Be one-time use by default.
- Have a maximum usage limit of 1.
- Record who generated it.
- Record when it was used.
- Prevent reuse and replay attacks.

## Registration Flow

1. Admin creates a member record.
2. Admin generates a unique invitation.
3. Invitation is sent through email or exported for manual sharing.
4. Member opens the invitation link.
5. System validates token, expiry, email, revocation, and usage status.
6. Member sets a password.
7. Email verification is completed.
8. Supabase Auth account is created.
9. The account is securely linked to the existing member record.
10. Invitation is atomically consumed.
11. Member can log in.

Prevent two people from using the same invitation simultaneously.

Use database transactions or atomic database functions to guarantee one-time consumption.

Do not allow an invitation issued to one email address to register another email address.

## Invitation Management

Admin should be able to:

- Generate an individual invitation.
- Generate bulk invitations.
- Send invitations through email.
- Export invitation links/codes to CSV.
- View pending invitations.
- View used invitations.
- View expired invitations.
- Revoke invitations.
- Retry failed email deliveries.

Use a proper email service abstraction.

Do not claim an email was delivered unless the provider confirms the result.

Never display plaintext invitation secrets in logs.

---

# 9. ADMIN MEMBER MANAGEMENT

The admin panel must support BOTH manual entry and bulk import.

## 9.1 Manual Member Entry

Create a form with appropriate fields:

- Full name.
- Email.
- Phone.
- District.
- Membership category.
- Membership status.
- Batch.
- University.
- Department.
- Graduation year.
- Profession.
- Organization.
- Address.
- Optional profile photo.

Allow authorized admins to:

- Create member records.
- Edit member records.
- Search members.
- Filter members.
- View member profiles.
- Archive or deactivate records.
- Change membership category.
- Change membership status.
- Generate invitations.

Do not create an authentication account automatically just because an admin creates a member record.

An account is created when the member successfully completes the invitation registration process.

## 9.2 Bulk Excel/CSV Import

Support:

- .csv
- .xlsx

Provide a downloadable import template.

The import workflow must be:

1. Upload file.
2. Read and validate rows.
3. Display a preview.
4. Detect duplicate email addresses.
5. Detect duplicate member records.
6. Validate required fields.
7. Identify invalid rows.
8. Allow correction and re-upload.
9. Confirm import.
10. Save valid records.
11. Show a detailed import summary.

Display:

- Total rows.
- Successful imports.
- Duplicate records.
- Invalid rows.
- Skipped rows.
- Failed rows.

Do not silently ignore invalid data.

Do not import duplicate members.

Use batch processing for large files.

Store import batch metadata and row-level status.

Provide downloadable error reports.

## 9.3 Bulk Invitations

After importing or selecting members, allow the admin to:

- Select individual members.
- Select multiple members.
- Generate invitations in bulk.
- Send invitations in batches.
- Export unique invitation links/codes.

Provide delivery status tracking.

---

# 10. MEMBER DASHBOARD

Create a dedicated member dashboard.

Include:

## Dashboard Overview

- Welcome message.
- Profile completion.
- Membership category.
- Membership status.
- Recent announcements.
- Upcoming events.
- Notifications.
- Quick actions.

## My Profile

Members can:

- View their profile.
- Update permitted personal information.
- Add education history.
- Add career history.
- Upload profile photo.
- Update contact information.
- Change privacy preferences.

Official fields such as membership status and member code must not be freely editable by ordinary members.

## Alumni Directory

Authenticated members with the required permission can:

- Search alumni.
- Filter alumni.
- View basic profile information.
- View permitted private contact information.

Private contact visibility must respect the member's own privacy settings.

## Digital Membership Card

Create a digital membership card containing:

- Member name.
- Member code.
- Profile photo.
- Membership category.
- Membership status.
- QR code or verification reference.

The verification mechanism must not expose private personal data.

---

# 11. PRIVACY AND CONTACT INFORMATION

Privacy is a critical requirement.

Separate public profile data from private contact data.

Use a dedicated contact_information table.

Allow visibility settings for:

- Email.
- Phone.
- Address.

Visibility options:

- public
- members
- private

Rules:

- Public visitors see only public information.
- Authenticated but inactive users do not automatically receive member-only contact access.
- Active legal members may access contact fields marked as members.
- Private fields are visible only to the owner and specifically authorized administrators.
- Administrative access must be logged where appropriate.

Enforce these rules in FastAPI and at the database layer.

Do not rely on frontend visibility controls.

Never return private information and simply hide it with CSS or JavaScript.

---

# 12. ADMIN DASHBOARD

Create a complete administration dashboard.

## Dashboard Statistics

Show actual database-driven statistics:

- Total members.
- Active members.
- Student members.
- Alumni members.
- Pending invitations.
- Registered users.
- Upcoming events.
- Recent registrations.

Do not use fabricated production statistics.

## Administration Modules

### Member Management
- Create.
- Edit.
- Search.
- Filter.
- Archive.
- Import.
- Export.
- Invitation generation.

### User Management
- View accounts.
- Disable accounts.
- Reactivate accounts.
- Manage roles.
- Review registration status.

### Role Management

Support:

- Super Admin.
- Membership Manager.
- Content Manager.
- Finance Manager.

Implement permission checks on the backend.

Do not allow an ordinary administrator to grant themselves higher privileges.

Protect Super Admin accounts from unauthorized modification or deletion.

### Content Management
- Create news.
- Edit news.
- Publish/unpublish news.
- Create events.
- Edit events.
- Manage committees.

### Audit Logs

Record important administrative actions:

- Member creation.
- Member updates.
- Membership status changes.
- Role changes.
- Invitation generation.
- Invitation revocation.
- Imports.
- Content publishing.
- Sensitive data access where appropriate.

Store actor, action, target, timestamp, and appropriate metadata.

Do not store passwords, access tokens, invitation secrets, or other credentials in audit logs.

---

# 13. DATABASE ARCHITECTURE

Use normalized PostgreSQL tables with proper relationships, foreign keys, constraints, and indexes.

Create complete SQL migrations.

Required tables:

## Identity and Access
- profiles
- roles
- permissions (if required)
- user_roles
- role_permissions (if required)

## Membership
- memberships
- contact_information
- education
- career

## Invitations
- invitations
- invitation_logs

## Content
- news
- events
- event_registrations
- committees
- committee_members

## Communication
- notifications
- email_logs

## Administration and Security
- audit_logs
- import_batches
- import_rows

## Finance (optional module)
- donations
- expenses
- transactions

Use Supabase's managed auth.users table for authentication.

Link profiles to auth.users using UUID foreign keys.

Do not create a duplicate password table.

## Important Database Rules

1. One person must have one account.
2. A member record may exist before an account.
3. A member record must not be duplicated during registration.
4. Email uniqueness must be handled carefully.
5. Use proper unique constraints.
6. Use foreign keys.
7. Use timestamps.
8. Use indexes for common searches.
9. Use database transactions for multi-step operations.
10. Use Alembic for schema versioning.

Create a clear Entity Relationship Diagram in the documentation.

---

# 14. BACKEND API ARCHITECTURE

Build a modular FastAPI application.

Create routers for:

- /api/v1/auth
- /api/v1/members
- /api/v1/profiles
- /api/v1/invitations
- /api/v1/imports
- /api/v1/roles
- /api/v1/news
- /api/v1/events
- /api/v1/committees
- /api/v1/notifications
- /api/v1/finance
- /api/v1/admin
- /api/v1/public

Implement:

- Request validation.
- Response schemas.
- Pagination.
- Filtering.
- Search.
- Sorting.
- Consistent error responses.
- Authentication dependencies.
- Permission dependencies.
- Database transaction handling.
- Proper HTTP status codes.

Generate interactive API documentation through FastAPI Swagger at /docs.

Use service layers for business logic.

Keep routers thin.

Do not put all backend logic inside main.py.

---

# 15. SECURITY REQUIREMENTS

Security must be considered from the beginning, not added at the end.

Implement:

## Authentication Security
- Supabase Auth integration.
- Server-side JWT verification.
- Token expiration validation.
- Secure session handling.
- Password reset through Supabase.
- Email verification.
- Admin MFA where supported.

## Authorization
- Role-Based Access Control.
- Database-level Row Level Security.
- Ownership checks.
- Server-side permission validation.
- Least privilege.

## Web Security
- SQL injection prevention through parameterized queries/ORM.
- XSS prevention through output encoding and safe DOM APIs.
- CSRF protection where cookie-based authentication is used.
- Strict CORS configuration.
- HTTPS-only production deployment.
- Secure HTTP headers.
- Input validation.
- File upload validation.
- Rate limiting.
- Brute-force protection.

## Sensitive Data
- Never expose service_role keys.
- Never commit .env files.
- Never log passwords or tokens.
- Hash invitation tokens.
- Restrict access to contact information.
- Use secure secret management.

## Database Security
- Enable RLS on relevant tables.
- Create policies for public, member, and administrator access.
- Test policies using different account roles.
- Avoid broad policies that expose all records.
- Protect audit logs from unauthorized modification.

## Backup
- Configure appropriate database backups.
- Document recovery procedures.
- Test restoration before production launch.

---

# 16. FRONTEND IMPLEMENTATION REQUIREMENTS

Create reusable JavaScript modules.

Implement:

- Central API client.
- Central authentication state management.
- Token handling.
- Protected page checks.
- Role-based UI rendering.
- Form validation.
- Loading indicators.
- Success messages.
- Error messages.
- Confirmation dialogs.
- Search and filter.
- Pagination.
- File upload.
- Responsive navigation.

All forms must connect to actual backend endpoints.

Do not create buttons that look functional but do nothing.

Do not use hardcoded fake responses in production code.

If an API is unavailable, show a proper error message.

Use proper empty states when no records are available.

Ensure accessibility and mobile responsiveness.

---

# 17. FILE STORAGE

Use Supabase Storage.

Create suitable storage buckets, such as:

- profile-photos
- news-images
- event-images
- documents

Apply appropriate access policies.

Validate:

- File type.
- File size.
- File extension.
- File ownership.
- Upload permission.

Do not allow arbitrary executable files.

Keep private documents in private buckets.

---

# 18. EMAIL AND NOTIFICATION SYSTEM

Create an email service abstraction.

Support:

- Invitation email.
- Email verification workflow.
- Password reset through Supabase Auth.
- Event announcements.
- Administrative notifications.

Email configuration must come from environment variables.

Implement delivery status and failure logging.

For bulk email:

- Use batches.
- Avoid blocking long-running API requests.
- Provide retry support.
- Avoid sending duplicate invitations.
- Use a background job/worker approach when needed.

Do not pretend that an email has been sent if credentials are not configured.

---
