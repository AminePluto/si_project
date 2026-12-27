# Accounts backend

The `accounts` Django app owns registration, login, user and student profiles,
staff roles, student documents, notifications, favourites, and account audit
records. Its API is mounted at `/api/v1/auth/`.

## Run locally

From the repository root:

```sh
cp .env.example .env
docker compose up --build
```

The backend waits for MySQL, applies migrations, and serves the API at
`http://localhost:8000`. The React app is available at `http://localhost:5173`.
Set local-only values in `.env`; do not commit it or put real credentials in
`.env.example`.

Initialize the groups and their permissions once the backend is running:

```sh
docker compose exec backend python manage.py create_default_groups
docker compose exec backend python manage.py configure_role_permissions
```

These commands are safe to rerun. Registration expects the `STUDENT` group to
exist. To run account tests:

```sh
docker compose exec backend python manage.py test accounts
```

## Account and role model

- `User` uses a unique email address for API login and a UUID primary key.
  Account status controls whether the account is active.
- A `Student` or `StaffMember` profile is linked one-to-one to a user.
  Students can also be linked to a university and academic period.
- Django groups represent roles: `STUDENT`, `ADMIN`,
  `ACCOMMODATION_OFFICER`, `RESIDENCE_MANAGER`, `FINANCE_OFFICER`,
  `RECEPTION_STAFF`, and `MAINTENANCE_STAFF`.
- `configure_role_permissions` synchronizes each role's Django permissions
  with the role mapping in `management/commands/configure_role_permissions.py`.
  Staff-management and application-management endpoints enforce those
  permissions.
- Student documents are stored under Django's private media root and may be
  downloaded by their owner or a user with `accounts.view_students`.

If a verified student account is missing its profile, an administrator can
repair it with the management command. Supply the user UUID and explicitly
confirm the account is a genuine student:

```sh
docker compose exec backend python manage.py repair_student_profile \
  <user-uuid> --confirm-genuine-student
```

Optional `--university-id` and `--student-number` arguments can also be
provided. The command refuses staff/admin accounts and accounts that already
have a student profile.

## API reference

All paths below are relative to `/api/v1/auth/`. Except for registration,
token endpoints, university listing, and academic-period listing, endpoints
require an access token in the header:

```http
Authorization: Bearer <access-token>
```

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `register/` | Register a student and student profile. Requires email, password, password confirmation, first and last name. |
| `POST` | `token/` | Exchange email and password for access and refresh tokens. |
| `POST` | `token/refresh/` | Refresh an access token. |
| `GET`, `PATCH` | `me/` | Read or update the authenticated user's own basic profile. |
| `GET`, `POST` | `staff/` | List or create staff accounts; requires `accounts.manage_staff`. |
| `PATCH` | `staff/<staff-uuid>/role/` | Change a staff member's role; requires `accounts.manage_staff`. |
| `PATCH` | `staff/<staff-uuid>/status/` | Change a staff member's status; requires `accounts.manage_staff`. |
| `GET` | `applications/manage/` | Check application-management access; requires `accounts.process_applications`. |
| `GET`, `PATCH` | `me/student-profile/` | Read or update the authenticated student's profile. |
| `GET` | `universities/` | List universities. |
| `GET` | `academic-periods/` | List academic periods. |
| `GET`, `POST` | `me/documents/` | List or upload the authenticated student's documents. Upload as multipart form data. |
| `GET` | `documents/<document-uuid>/download/` | Download a document owned by the user or accessible with `accounts.view_students`. |
| `GET` | `me/notifications/` | List recent notifications and the unread count. |
| `PATCH` | `me/notifications/<notification-uuid>/read/` | Mark one of the user's notifications as read. |
| `POST` | `me/notifications/read-all/` | Mark all of the user's notifications as read. |
| `GET`, `POST` | `me/favourites/` | List or add the authenticated user's favourites. |
| `PATCH`, `DELETE` | `me/favourites/<favourite-uuid>/` | Update ordering or remove one of the user's favourites. |

The access token lifetime is 30 minutes and the refresh token lifetime is one
day. API login accepts `email` and `password`; the token response also includes
the user's profile and role names.

## Code map

- `models.py`: account, profile, university, academic-period, and related
  records.
- `serializers.py`: request validation and API representations.
- `views.py` and `urls.py`: API behavior and routes.
- `permissions.py` and `role_choices.py`: permission checks and staff role
  names.
- `services.py`: shared account-related services such as notifications and
  audit records.
- `management/commands/`: role initialization and student-profile repair.
- `tests.py`: account API and management-command tests.

