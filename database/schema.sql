-- RDWSA schema (PostgreSQL 15+ / Supabase). auth.users is managed by Supabase Auth.
CREATE SEQUENCE IF NOT EXISTS member_code_seq;

CREATE TABLE profiles (
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email text NOT NULL,
  full_name text NOT NULL,
  account_status text NOT NULL DEFAULT 'active' CHECK (account_status IN ('active','disabled')),
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE roles (
  id serial PRIMARY KEY,
  name text NOT NULL UNIQUE,
  description text NOT NULL
);
CREATE TABLE permissions (
  id serial PRIMARY KEY,
  code text NOT NULL UNIQUE
);
CREATE TABLE role_permissions (
  role_id int NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  permission_id int NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,
  PRIMARY KEY (role_id, permission_id)
);
CREATE TABLE user_roles (
  user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  role_id int NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
  granted_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, role_id)
);

CREATE TABLE memberships (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  member_code text NOT NULL UNIQUE DEFAULT ('RDW-' || to_char(now(),'YYYY') || '-' || lpad(nextval('member_code_seq')::text, 5, '0')),
  profile_id uuid UNIQUE REFERENCES profiles(id) ON DELETE SET NULL,
  full_name text NOT NULL,
  email text NOT NULL,
  district text,
  category text NOT NULL DEFAULT 'student' CHECK (category IN ('student','alumni')),
  status text NOT NULL DEFAULT 'pending_verification' CHECK (status IN ('active','inactive','suspended','pending_verification')),
  batch text,
  university text,
  department text,
  graduation_year int CHECK (graduation_year BETWEEN 1950 AND 2100),
  profession text,
  organization text,
  bio text,
  photo_path text,
  listed_publicly boolean NOT NULL DEFAULT true,
  organization_visibility text NOT NULL DEFAULT 'members' CHECK (organization_visibility IN ('public','members','private')),
  photo_visibility text NOT NULL DEFAULT 'members' CHECK (photo_visibility IN ('public','members','private')),
  card_token text NOT NULL UNIQUE DEFAULT replace(gen_random_uuid()::text,'-',''),
  archived_at timestamptz,
  created_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE contact_information (
  membership_id uuid PRIMARY KEY REFERENCES memberships(id) ON DELETE CASCADE,
  email text,
  phone text,
  address text,
  email_visibility text NOT NULL DEFAULT 'private' CHECK (email_visibility IN ('public','members','private')),
  phone_visibility text NOT NULL DEFAULT 'private' CHECK (phone_visibility IN ('public','members','private')),
  address_visibility text NOT NULL DEFAULT 'private' CHECK (address_visibility IN ('public','members','private')),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE education (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  membership_id uuid NOT NULL REFERENCES memberships(id) ON DELETE CASCADE,
  institution text NOT NULL,
  degree text NOT NULL,
  field text,
  start_year int,
  end_year int,
  CHECK (end_year IS NULL OR start_year IS NULL OR end_year >= start_year)
);
CREATE TABLE career (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  membership_id uuid NOT NULL REFERENCES memberships(id) ON DELETE CASCADE,
  title text NOT NULL,
  organization text NOT NULL,
  start_year int,
  end_year int,
  CHECK (end_year IS NULL OR start_year IS NULL OR end_year >= start_year)
);

CREATE TABLE invitations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  membership_id uuid NOT NULL REFERENCES memberships(id) ON DELETE CASCADE,
  email text NOT NULL,
  token_hash text NOT NULL UNIQUE,
  code_hash text NOT NULL UNIQUE,
  expires_at timestamptz NOT NULL,
  max_uses int NOT NULL DEFAULT 1 CHECK (max_uses = 1),
  use_count int NOT NULL DEFAULT 0 CHECK (use_count BETWEEN 0 AND 1),
  used_at timestamptz,
  used_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  revoked_at timestamptz,
  revoked_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  delivery_status text NOT NULL DEFAULT 'not_sent' CHECK (delivery_status IN ('not_sent','queued','sent','captured','failed')),
  delivery_error text,
  sent_at timestamptz,
  created_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE invitation_logs (
  id bigserial PRIMARY KEY,
  invitation_id uuid NOT NULL REFERENCES invitations(id) ON DELETE CASCADE,
  event text NOT NULL,
  actor_id uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE news (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  body text NOT NULL,
  image_path text,
  published boolean NOT NULL DEFAULT false,
  published_at timestamptz,
  created_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE events (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  description text NOT NULL,
  location text NOT NULL,
  starts_at timestamptz NOT NULL,
  ends_at timestamptz,
  capacity int CHECK (capacity > 0),
  image_path text,
  published boolean NOT NULL DEFAULT false,
  published_at timestamptz,
  created_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (ends_at IS NULL OR ends_at >= starts_at)
);
CREATE TABLE event_registrations (
  event_id uuid NOT NULL REFERENCES events(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (event_id, user_id)
);
CREATE TABLE committees (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  term text NOT NULL,
  is_current boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE committee_members (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  committee_id uuid NOT NULL REFERENCES committees(id) ON DELETE CASCADE,
  membership_id uuid REFERENCES memberships(id) ON DELETE SET NULL,
  name text NOT NULL,
  designation text NOT NULL,
  note text,
  sort_order int NOT NULL DEFAULT 100
);

CREATE TABLE notifications (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  title text NOT NULL,
  body text NOT NULL,
  read_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE email_logs (
  id bigserial PRIMARY KEY,
  recipient text NOT NULL,
  kind text NOT NULL,
  status text NOT NULL,
  provider text NOT NULL,
  provider_message_id text,
  error text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE audit_logs (
  id bigserial PRIMARY KEY,
  actor_id uuid,
  action text NOT NULL,
  target_type text NOT NULL,
  target_id text,
  metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE import_batches (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  filename text NOT NULL,
  status text NOT NULL DEFAULT 'preview' CHECK (status IN ('preview','completed')),
  total_rows int NOT NULL DEFAULT 0,
  created_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  completed_at timestamptz
);
CREATE TABLE import_rows (
  id bigserial PRIMARY KEY,
  batch_id uuid NOT NULL REFERENCES import_batches(id) ON DELETE CASCADE,
  row_number int NOT NULL,
  data jsonb NOT NULL,
  status text NOT NULL CHECK (status IN ('valid','invalid','duplicate','imported','skipped','failed')),
  errors jsonb NOT NULL DEFAULT '[]'::jsonb,
  membership_id uuid REFERENCES memberships(id) ON DELETE SET NULL
);

CREATE TABLE donations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  donor_name text NOT NULL,
  membership_id uuid REFERENCES memberships(id) ON DELETE SET NULL,
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  method text,
  note text,
  occurred_on date NOT NULL,
  recorded_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE expenses (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  title text NOT NULL,
  category text,
  amount numeric(12,2) NOT NULL CHECK (amount > 0),
  note text,
  occurred_on date NOT NULL,
  recorded_by uuid REFERENCES profiles(id) ON DELETE SET NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
-- Append-only ledger: corrections are recorded as reversing rows.
CREATE TABLE transactions (
  id bigserial PRIMARY KEY,
  kind text NOT NULL CHECK (kind IN ('income','expense')),
  amount numeric(12,2) NOT NULL,
  description text NOT NULL,
  donation_id uuid REFERENCES donations(id) ON DELETE RESTRICT,
  expense_id uuid REFERENCES expenses(id) ON DELETE RESTRICT,
  occurred_on date NOT NULL,
  recorded_by uuid,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE contact_messages (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  email text NOT NULL,
  subject text NOT NULL,
  message text NOT NULL,
  handled boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE site_content (
  key text PRIMARY KEY,
  value text NOT NULL DEFAULT '',
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION '% is append-only', TG_TABLE_NAME; END $$;
CREATE TRIGGER audit_logs_append_only BEFORE UPDATE OR DELETE ON audit_logs FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER transactions_append_only BEFORE UPDATE OR DELETE ON transactions FOR EACH ROW EXECUTE FUNCTION forbid_change();

INSERT INTO roles (name, description) VALUES
 ('super_admin','Full control, including roles'),
 ('membership_manager','Members, imports, invitations and accounts'),
 ('content_manager','News, events, committees and site content'),
 ('finance_manager','Donations and expenses'),
 ('member','Registered member');
INSERT INTO permissions (code) VALUES
 ('members.read'),('members.write'),('members.status'),('members.contact.read'),('invitations.manage'),
 ('imports.manage'),('users.manage'),('roles.manage'),('content.manage'),('finance.manage'),('audit.read'),('messages.read');
INSERT INTO role_permissions SELECT r.id, p.id FROM roles r, permissions p WHERE
 r.name='super_admin'
 OR (r.name='membership_manager' AND p.code IN ('members.read','members.write','members.status','members.contact.read','invitations.manage','imports.manage','users.manage'))
 OR (r.name='content_manager' AND p.code IN ('content.manage','messages.read'))
 OR (r.name='finance_manager' AND p.code IN ('finance.manage'));

INSERT INTO site_content (key, value) VALUES
 ('about_history', ''),
 ('mission', 'To support students from Rangpur Division through their studies and keep them connected with alumni who can guide them.'),
 ('vision', 'A community where no student from our region has to find their way alone.'),
 ('objectives', E'Help new students settle in\nConnect students with alumni mentors\nSupport members facing hardship\nPreserve the culture of our region'),
 ('activities', ''),
 ('organisation', ''),
 ('contact_email', ''),('contact_phone', ''),('contact_address', ''),
 ('facebook_url', ''),('linkedin_url', ''),('youtube_url', '');
