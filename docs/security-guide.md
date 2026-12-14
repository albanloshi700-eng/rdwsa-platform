# Security

## Authentication
Passwords go from the browser to Supabase Auth over HTTPS; this application has no password table. The API
verifies each access token's signature (JWKS, or HS256 secret on legacy projects), expiry, issuer and audience,
then loads the account: disabled or unknown accounts are refused on every request. Login attempt limits are
Supabase's (Authentication > Rate limits).

## Authorization
Roles map to permissions in the database (`role_permissions`); every route declares what it needs. Only super
admins change roles, nobody changes their own, and the last super admin cannot be removed or disabled.

## Privacy
`backend/app/services/privacy.py` decides which fields a viewer gets. Hidden fields are left out of the response.
Staff who open a member's contact details, or export them, are written to the audit log.

## Database
The API connects as the table owner and enforces permissions itself. Row Level Security protects the other door:
Supabase's Data API, which anyone with the public anon key can call. Default is deny, clients cannot write, and
contact details for members go through `visible_contact()`, which masks column by column. Audit logs and the
finance ledger reject updates and deletes. A database owner can still bypass all of this, so guard that password.

## Invitations
256-bit link tokens and 60-bit codes, stored only as HMAC-SHA256 with a server pepper, bound to one email,
single use (row-locked), expiring and revocable. The link keeps its token in the URL fragment.

## Web
Strict CORS, CSP and security headers; no inline script and no `innerHTML`; bearer tokens (no cookies, so no CSRF
surface); ORM parameterised queries; spreadsheet formula escaping in exports; request and upload size limits.
Images are decoded and re-encoded, which drops EXIF/GPS data. Session tokens are kept in `localStorage`, so
treat any new third-party script as a serious change.

## Secrets
Keep them in Render and local `.env` only. The service role key must never reach the frontend or Git. If it
leaks, rotate it in Supabase at once.

## Limits to know
In-memory rate limiting (one instance, proxy-reported address). No malware scanning (only re-encoded images are
accepted). No automatic session revocation list: disabling an account blocks the API immediately.
