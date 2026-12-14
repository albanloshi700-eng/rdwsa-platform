# Deployment guide

Order: GitHub, Supabase, Render, Vercel, then connect them.

## 1. GitHub
```bash
git init && git add . && git commit -m "RDWSA platform"
git branch -M main && git remote add origin https://github.com/YOUR_NAME/rdwsa.git && git push -u origin main
```
Check that no `.env` file is in the commit.

## 2. Supabase
1. Create a project. Keep the database password safe. Choose a region near Bangladesh (Singapore or Mumbai).
2. **Connect** button: copy the **Session pooler** connection string (Render cannot use the IPv6-only direct one).
3. **Project settings > API**: copy the project URL, the anon (publishable) key and the service role (secret) key.
   If your project signs tokens with the legacy JWT secret, copy that too.
4. **Authentication > Sign In / Providers**: turn **off** "Allow new users to sign up", keep **Email** enabled and
   "Confirm email" on. Invitations still work, because the server creates accounts through the admin API.
5. **Authentication > URL configuration**: Site URL = your Vercel address. Add redirect URL
   `https://YOUR-SITE/login.html` (and `http://localhost:5500/login.html` for local work).
6. **Authentication > Emails > SMTP**: add your own SMTP. The built-in sender is for testing only and will not
   reliably deliver password reset emails to your members.
7. Apply the schema from your computer:
   ```bash
   cp backend/.env.example backend/.env     # set DATABASE_URL at least
   cd backend && alembic upgrade head
   ```
8. **Storage**: check that `profile-photos`, `news-images`, `event-images` and `documents` exist.
9. **Table editor**: every table should show RLS enabled.

## 3. Email provider
Registration sends a verification email, so this is required. Render's free plan blocks SMTP ports, so use an
HTTP API: `EMAIL_PROVIDER=brevo` with `BREVO_API_KEY`, or `EMAIL_PROVIDER=resend` with `RESEND_API_KEY`.
Verify your sender address or domain with the provider and set `EMAIL_FROM` to it.

## 4. Render (API)
1. **New > Blueprint**, pick the repository. `render.yaml` sets the build, start and health check.
2. Enter the values it asks for. `APP_ENV=production` refuses to start with a weak pepper or non-HTTPS origins.
3. `FRONTEND_URL=https://YOUR-SITE` and `CORS_ORIGINS=https://YOUR-SITE` (no trailing slash; comma separated).
4. When live, `https://YOUR-SERVICE.onrender.com/health` returns `{"status":"ok"}`.

Never change `INVITATION_PEPPER` afterwards, or unused invitations stop working.
Free services sleep when idle, so the first request after a quiet period is slow.
Without the blueprint: build `pip install -r backend/requirements.txt`, start
`cd backend && alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'`.

## 5. Vercel (website)
1. Edit `frontend/assets/js/config.js`: replace `YOUR-RENDER-SERVICE` with your service name. Commit and push.
2. **Add New > Project**, import the repository, set **Root Directory** to `frontend`, framework **Other**,
   no build command, output directory left empty.
3. Deploy, then put the final address into Render (`FRONTEND_URL`, `CORS_ORIGINS`) and Supabase (URL settings).

**Custom domain:** add it under Vercel > Settings > Domains and create the DNS records shown. Update the same three
settings. If the API gets its own domain, add it to `connect-src` in `frontend/vercel.json`.

## 6. First super admin
1. Supabase > Authentication > Users > **Add user**, with your email, a strong password and auto-confirm.
2. With `backend/.env` pointing at production:
   ```bash
   cd backend && python -m app.cli create-super-admin --email you@example.com --name "Your Name"
   ```
3. Sign in, open **Member portal > Privacy and security** (or `/member/privacy-settings.html`) and set up two-step
   verification. Then set `REQUIRE_ADMIN_MFA=true` on Render. Every administrator must enrol before then.

## 7. Backups and recovery
Check what your Supabase plan includes; do not assume backups exist on the free plan. Schedule your own:
```bash
pg_dump "$DATABASE_URL" --data-only -Fc -t 'public.*' -T public.alembic_version \
  -t auth.users -t auth.identities -t auth.mfa_factors -f rdwsa-$(date +%F).dump
```
Store it encrypted and off the server (it contains personal data). The schema itself comes from Git. Storage files
are not in the dump; download the buckets separately.

**Restore into a new, empty project:**
```bash
cd backend && DATABASE_URL="NEW_URL" alembic upgrade head
psql "NEW_URL" -c "TRUNCATE roles, permissions, role_permissions, site_content CASCADE"
pg_restore --data-only --single-transaction -d "NEW_URL" ../rdwsa-DATE.dump
```
This procedure was tested on local PostgreSQL for the application tables and a stand-in `auth.users`, not on
Supabase's real `auth` schema. **Before launch**, run it against a second Supabase project and confirm you can sign in.

## 8. Checks before inviting members
- [ ] Invite yourself with a second address: email arrives, account is created, verification link works.
- [ ] The same link cannot be used again.
- [ ] Upload a profile photo and publish a news item with an image.
- [ ] "I forgot my password" email arrives and the new password works.
- [ ] Signed out, the alumni page shows no contact details that were not made public.
- [ ] Restore test completed.
