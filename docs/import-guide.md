# Bulk import

Download the template from **Import members** (CSV or Excel). Keep the header row, one member per row.

| Column | Required | Notes |
|---|---|---|
| full_name | yes | |
| email | yes | must be unique; invitations go here |
| category | yes | `student` or `alumni` |
| status | no | `active`, `inactive`, `suspended`, `pending_verification` (default) |
| phone | no | format the column as text to keep the leading 0 |
| district, batch, university, department, profession, organization, address | no | |
| graduation_year | no | 1950 to 2100 |

Limits: 5 MB and 5,000 rows. Upload, check the preview, then confirm. Duplicates (same email or phone, or same
name, university, department and batch) and invalid rows are never imported. Download the error report, fix those
rows and upload them again.
