# API

Base path `/api/v1`. Send `Authorization: Bearer <Supabase access token>`. Interactive docs: `/docs`.
Errors: `{"error": {"code", "message", "details"?}}` with 400, 401, 403, 404, 409, 410, 413, 422, 429, 502 or 503.
Lists take `page` and `size` and return `items`, `total`, `page`, `size`, `pages`. Health check: `GET /health`.

## auth

| Method | Path | Access |
|---|---|---|
| GET | `/auth/config` | public |
| GET | `/auth/me` | signed in |
| POST | `/auth/invitations/check` | public |
| POST | `/auth/register` | public |

## public

| Method | Path | Access |
|---|---|---|
| GET | `/public/site` | public |
| GET | `/public/stats` | public |
| GET | `/public/alumni` | public |
| GET | `/public/committees` | public |
| GET | `/public/committees/current` | public |
| GET | `/public/news` | public |
| GET | `/public/news/{item_id}` | public |
| GET | `/public/events` | public |
| GET | `/public/events/{item_id}` | public |
| GET | `/public/verify/{card_token}` | public |
| POST | `/public/contact` | public |

## members

| Method | Path | Access |
|---|---|---|
| GET | `/members` | `members.read` |
| GET | `/members/directory` | active member |
| GET | `/members/export.csv` | `members.contact.read` |
| POST | `/members` | `members.write` |
| GET | `/members/{member_id}` | `members.read` |
| PATCH | `/members/{member_id}` | `members.write` |
| POST | `/members/{member_id}/archive` | `members.write` |
| POST | `/members/{member_id}/photo` | `members.write` |

## profiles

| Method | Path | Access |
|---|---|---|
| GET | `/profiles/me` | member |
| PATCH | `/profiles/me` | member |
| PUT | `/profiles/me/privacy` | member |
| POST | `/profiles/me/graduate` | member |
| POST | `/profiles/me/photo` | member |
| GET | `/profiles/me/card` | member |
| POST | `/profiles/me/education` | member |
| DELETE | `/profiles/me/education/{item_id}` | member |
| POST | `/profiles/me/career` | member |
| DELETE | `/profiles/me/career/{item_id}` | member |

## invitations

| Method | Path | Access |
|---|---|---|
| GET | `/invitations` | `invitations.manage` |
| POST | `/invitations` | `invitations.manage` |
| POST | `/invitations/{invitation_id}/revoke` | `invitations.manage` |
| POST | `/invitations/{invitation_id}/resend` | `invitations.manage` |

## imports

| Method | Path | Access |
|---|---|---|
| GET | `/imports/template.csv` | `imports.manage` |
| GET | `/imports/template.xlsx` | `imports.manage` |
| GET | `/imports` | `imports.manage` |
| POST | `/imports` | `imports.manage` |
| GET | `/imports/{batch_id}` | `imports.manage` |
| GET | `/imports/{batch_id}/rows` | `imports.manage` |
| POST | `/imports/{batch_id}/confirm` | `imports.manage` |
| GET | `/imports/{batch_id}/errors.csv` | `imports.manage` |

## roles

| Method | Path | Access |
|---|---|---|
| GET | `/roles` | `users.manage` |
| GET | `/roles/users` | `users.manage` |
| GET | `/roles/users/{user_id}/verification` | `users.manage` |
| PUT | `/roles/users/{user_id}/status` | `users.manage` |
| POST | `/roles/users/{user_id}/grant` | `roles.manage` |
| POST | `/roles/users/{user_id}/revoke` | `roles.manage` |

## news

| Method | Path | Access |
|---|---|---|
| GET | `/news` | `content.manage` |
| POST | `/news` | `content.manage` |
| PUT | `/news/{item_id}` | `content.manage` |
| POST | `/news/{item_id}/image` | `content.manage` |
| DELETE | `/news/{item_id}` | `content.manage` |

## events

| Method | Path | Access |
|---|---|---|
| GET | `/events` | `content.manage` |
| POST | `/events` | `content.manage` |
| PUT | `/events/{item_id}` | `content.manage` |
| POST | `/events/{item_id}/image` | `content.manage` |
| DELETE | `/events/{item_id}` | `content.manage` |
| GET | `/events/mine/registrations` | active member |
| GET | `/events/{item_id}/registrations` | `content.manage` |
| POST | `/events/{item_id}/register` | active member |
| DELETE | `/events/{item_id}/register` | active member |

## committees

| Method | Path | Access |
|---|---|---|
| GET | `/committees` | `content.manage` |
| POST | `/committees` | `content.manage` |
| PUT | `/committees/{item_id}` | `content.manage` |
| DELETE | `/committees/{item_id}` | `content.manage` |
| POST | `/committees/{item_id}/members` | `content.manage` |
| DELETE | `/committees/members/{entry_id}` | `content.manage` |

## notifications

| Method | Path | Access |
|---|---|---|
| GET | `/notifications` | signed in |
| POST | `/notifications/read-all` | signed in |
| POST | `/notifications/{item_id}/read` | signed in |
| POST | `/notifications/announce` | `content.manage` |

## finance

| Method | Path | Access |
|---|---|---|
| GET | `/finance` | `finance.manage` |
| POST | `/finance/donations` | `finance.manage` |
| POST | `/finance/expenses` | `finance.manage` |
| POST | `/finance/transactions/{tx_id}/reverse` | `finance.manage` |
| GET | `/finance/export.csv` | `finance.manage` |

## admin

| Method | Path | Access |
|---|---|---|
| GET | `/admin/stats` | any administrator |
| GET | `/admin/audit-logs` | `audit.read` |
| GET | `/admin/messages` | `messages.read` |
| POST | `/admin/messages/{item_id}/handled` | `messages.read` |
| PUT | `/admin/site-content` | `content.manage` |
