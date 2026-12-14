# Database design

`auth.users` belongs to Supabase. A membership can exist before an account; registration links them.

```mermaid
erDiagram
  AUTH_USERS ||--o| PROFILES : "is"
  PROFILES ||--o{ USER_ROLES : has
  ROLES ||--o{ USER_ROLES : grants
  ROLES ||--o{ ROLE_PERMISSIONS : includes
  PERMISSIONS ||--o{ ROLE_PERMISSIONS : in
  PROFILES |o--o| MEMBERSHIPS : "linked to"
  MEMBERSHIPS ||--o| CONTACT_INFORMATION : has
  MEMBERSHIPS ||--o{ EDUCATION : has
  MEMBERSHIPS ||--o{ CAREER : has
  MEMBERSHIPS ||--o{ INVITATIONS : receives
  INVITATIONS ||--o{ INVITATION_LOGS : records
  EVENTS ||--o{ EVENT_REGISTRATIONS : has
  PROFILES ||--o{ EVENT_REGISTRATIONS : makes
  COMMITTEES ||--o{ COMMITTEE_MEMBERS : has
  MEMBERSHIPS |o--o{ COMMITTEE_MEMBERS : "may be"
  PROFILES ||--o{ NOTIFICATIONS : receives
  IMPORT_BATCHES ||--o{ IMPORT_ROWS : contains
  IMPORT_ROWS }o--o| MEMBERSHIPS : created
  MEMBERSHIPS |o--o{ DONATIONS : gives
  DONATIONS |o--o{ TRANSACTIONS : ledger
  EXPENSES |o--o{ TRANSACTIONS : ledger
```
Standalone tables: `news`, `events`, `email_logs`, `audit_logs`, `contact_messages`, `site_content`.

Key rules: unique lower-case email on memberships and profiles; `memberships.profile_id` unique (one account per
person); at most one open invitation per membership; at most one current committee; `use_count` is 0 or 1.
Full definitions: `database/schema.sql`, `indexes.sql`, `policies.sql`.
