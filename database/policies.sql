-- Row Level Security. The FastAPI service connects as the table owner and enforces
-- permissions itself. These policies protect Supabase's Data API, which anyone holding
-- the public anon key can call directly. Default is deny.

CREATE FUNCTION public.has_permission(perm text) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (SELECT 1 FROM user_roles ur
    JOIN profiles p ON p.id = ur.user_id AND p.account_status = 'active'
    JOIN role_permissions rp ON rp.role_id = ur.role_id
    JOIN permissions pm ON pm.id = rp.permission_id
    WHERE ur.user_id = auth.uid() AND pm.code = perm)
$$;

CREATE FUNCTION public.is_active_member() RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT EXISTS (SELECT 1 FROM memberships m JOIN profiles p ON p.id = m.profile_id
    WHERE p.id = auth.uid() AND p.account_status = 'active' AND m.status = 'active' AND m.archived_at IS NULL)
$$;

-- Column-level masking for contact details (RLS alone cannot hide individual columns).
CREATE FUNCTION public.visible_contact(target uuid)
RETURNS TABLE (email text, phone text, address text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS $$
  SELECT
    CASE WHEN v.own OR c.email_visibility='public' OR (c.email_visibility='members' AND v.mem) THEN c.email END,
    CASE WHEN v.own OR c.phone_visibility='public' OR (c.phone_visibility='members' AND v.mem) THEN c.phone END,
    CASE WHEN v.own OR c.address_visibility='public' OR (c.address_visibility='members' AND v.mem) THEN c.address END
  FROM contact_information c
  JOIN memberships m ON m.id = c.membership_id AND m.archived_at IS NULL
  CROSS JOIN LATERAL (SELECT
     (m.profile_id IS NOT NULL AND m.profile_id = auth.uid()) OR public.has_permission('members.contact.read') AS own,
     public.is_active_member() AS mem) v
  WHERE c.membership_id = target
$$;

DO $$
DECLARE t record;
BEGIN
  FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', t.tablename);
    EXECUTE format('REVOKE ALL ON public.%I FROM anon, authenticated', t.tablename);
  END LOOP;
END $$;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM anon, authenticated;

GRANT SELECT ON news, events, committees, committee_members, site_content TO anon, authenticated;
CREATE POLICY news_published ON news FOR SELECT TO anon, authenticated USING (published OR public.has_permission('content.manage'));
CREATE POLICY events_published ON events FOR SELECT TO anon, authenticated USING (published OR public.has_permission('content.manage'));
CREATE POLICY committees_read ON committees FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY committee_members_read ON committee_members FOR SELECT TO anon, authenticated USING (true);
CREATE POLICY site_content_read ON site_content FOR SELECT TO anon, authenticated USING (true);

GRANT SELECT ON profiles, memberships, contact_information, education, career, notifications, user_roles, audit_logs,
  invitations, donations, expenses, transactions TO authenticated;
CREATE POLICY profiles_own ON profiles FOR SELECT TO authenticated USING (id = auth.uid() OR public.has_permission('users.manage'));
CREATE POLICY user_roles_own ON user_roles FOR SELECT TO authenticated USING (user_id = auth.uid() OR public.has_permission('roles.manage'));
CREATE POLICY memberships_own ON memberships FOR SELECT TO authenticated USING (profile_id = auth.uid() OR public.has_permission('members.read'));
CREATE POLICY contact_own ON contact_information FOR SELECT TO authenticated USING (
  public.has_permission('members.contact.read') OR EXISTS (SELECT 1 FROM memberships m WHERE m.id = membership_id AND m.profile_id = auth.uid()));
CREATE POLICY education_own ON education FOR SELECT TO authenticated USING (
  public.has_permission('members.read') OR EXISTS (SELECT 1 FROM memberships m WHERE m.id = membership_id AND m.profile_id = auth.uid()));
CREATE POLICY career_own ON career FOR SELECT TO authenticated USING (
  public.has_permission('members.read') OR EXISTS (SELECT 1 FROM memberships m WHERE m.id = membership_id AND m.profile_id = auth.uid()));
CREATE POLICY notifications_own ON notifications FOR SELECT TO authenticated USING (user_id = auth.uid());
CREATE POLICY audit_read ON audit_logs FOR SELECT TO authenticated USING (public.has_permission('audit.read'));
CREATE POLICY invitations_admin ON invitations FOR SELECT TO authenticated USING (public.has_permission('invitations.manage'));
CREATE POLICY donations_admin ON donations FOR SELECT TO authenticated USING (public.has_permission('finance.manage'));
CREATE POLICY expenses_admin ON expenses FOR SELECT TO authenticated USING (public.has_permission('finance.manage'));
CREATE POLICY transactions_admin ON transactions FOR SELECT TO authenticated USING (public.has_permission('finance.manage'));

-- Storage buckets (only on Supabase). Uploads go through the API with the service key,
-- so no client write policies are created: anon/authenticated cannot write.
DO $$
BEGIN
  IF to_regclass('storage.buckets') IS NOT NULL THEN
    INSERT INTO storage.buckets (id, name, public, file_size_limit, allowed_mime_types) VALUES
      ('profile-photos','profile-photos', false, 3145728, ARRAY['image/jpeg','image/png','image/webp']),
      ('news-images','news-images', true, 3145728, ARRAY['image/jpeg','image/png','image/webp']),
      ('event-images','event-images', true, 3145728, ARRAY['image/jpeg','image/png','image/webp']),
      ('documents','documents', false, 5242880, ARRAY['application/pdf'])
    ON CONFLICT (id) DO NOTHING;
  END IF;
END $$;
