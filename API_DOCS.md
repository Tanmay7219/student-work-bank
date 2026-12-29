# Work Bank — Backend Architecture & REST API Documentation

## 1. Project Folder Structure

```text
stitch_student_work_bank/
├── .env.example                 # Environment variable template (safe to commit)
├── .env                         # Local dev environment (gitignored)
├── .gitignore
├── requirements.txt
├── manage.py
├── db.sqlite3                   # Default local dev database
├── config/                      # Django project configuration
│   ├── __init__.py              # Optional PyMySQL hook when DB_ENGINE=mysql
│   ├── settings.py              # Env vars, SQLite/MySQL, DRF, Simple JWT, CORS
│   ├── urls.py                  # Routes /admin/, /api/, and frontend pages /
│   ├── wsgi.py
│   └── asgi.py
├── workbank/                    # Domain models, web views, forms, admin, seed data
│   ├── models.py                # Profile, Job, Application, SavedJob, Earning, Review, Message
│   ├── views.py                 # Server-rendered Stitch UI views
│   ├── forms.py
│   ├── urls.py
│   ├── admin.py
│   ├── context_processors.py
│   ├── tests.py
│   └── management/commands/seed_data.py
├── api/                         # Modular DRF + Simple JWT REST API
│   ├── apps.py
│   ├── exceptions.py            # Consistent JSON error envelope
│   ├── permissions.py           # Role-based access control (Student / Employer / Owner)
│   ├── serializers.py           # Request/response validation & serialization
│   ├── views.py                 # Auth, Stats, Jobs, Applications, Earnings, Profiles, Reviews, Messages
│   ├── urls.py
│   └── tests.py                 # Complete API & JWT test suite
├── templates/                   # Existing Stitch frontend templates (UI preserved)
│   ├── base.html
│   └── workbank/*.html
└── static/
    └── js/api.js                # Reusable API + JWT client with auto-refresh & toasts
```

---

## 2. Database Configuration

By default the project uses **SQLite** (`DB_ENGINE=sqlite`) with zero setup required.

To switch to **MySQL**:
1. Create a MySQL database:
   ```sql
   CREATE DATABASE workbank_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
2. Update `.env`:
   ```env
   DB_ENGINE=mysql
   DB_NAME=workbank_db
   DB_USER=root
   DB_PASSWORD=your_password
   DB_HOST=127.0.0.1
   DB_PORT=3306
   ```
3. Apply migrations and seed demo data:
   ```powershell
   .\.venv\Scripts\python.exe manage.py migrate
   .\.venv\Scripts\python.exe manage.py seed_data
   ```

---

## 3. REST API Endpoints (`/api/`)

Authentication uses **Simple JWT** (`Authorization: Bearer <access_token>`) with session CSRF fallback for the built-in browser frontend.

### Authentication & Account
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register/` | Public | Register a Student or Employer; returns profile + JWT pair |
| `POST` | `/api/auth/login/` | Public | Sign in with email & password; returns profile + JWT pair |
| `POST` | `/api/auth/token/refresh/` | Public | Rotate refresh token & issue new access token |
| `POST` | `/api/auth/token/verify/` | Public | Verify a JWT token |
| `POST` | `/api/auth/logout/` | Authenticated | Blacklist the refresh token |
| `GET`, `PATCH` | `/api/auth/me/` | Authenticated | Retrieve or update the logged-in user's profile |
| `POST` | `/api/auth/change-password/` | Authenticated | Change password with Django password validators |

### Public Stats & Jobs
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/stats/` | Public | Network metrics & featured open job |
| `GET` | `/api/jobs/` | Public | List/search/filter open jobs (`q`, `category`, `min_pay`, `max_pay`, `deadline`, `saved`, `sort`, `mine=1`) |
| `POST` | `/api/jobs/` | Employer | Create a new job listing (draft or open) |
| `GET` | `/api/jobs/<id>/` | Public (owner for drafts) | Retrieve full job details |
| `PATCH` / `PUT` | `/api/jobs/<id>/` | Owner Employer | Edit listing or change status |
| `DELETE` | `/api/jobs/<id>/` | Owner Employer | Delete listing |
| `POST` | `/api/jobs/<id>/save/` | Authenticated | Toggle bookmark on a job |
| `GET` | `/api/saved-jobs/` | Authenticated | List current user's bookmarked jobs |

### Applications & Earnings
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/applications/` | Authenticated | Student sees own applications; Employer sees applications for their jobs |
| `POST` | `/api/applications/` | Student | Apply to an open job (`job`, `cover_note`, `portfolio_url`) |
| `GET` | `/api/applications/<id>/` | Participant | View application details |
| `PATCH` | `/api/applications/<id>/` | Owner Employer | Update status; setting `completed` auto-creates an `Earning` record |
| `DELETE` | `/api/applications/<id>/` | Owner Student | Withdraw application |
| `GET` | `/api/earnings/?period=30d\|ytd` | Student | Earnings list + chart buckets (`30d` or `ytd`) |

### Profiles, Reviews & Messaging
| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/profiles/` | Public | List/search profiles (`role`, `q`) |
| `GET` | `/api/profiles/<user_id>/` | Public | View public profile |
| `PATCH` | `/api/profiles/<user_id>/` | Owner | Update own profile |
| `GET` | `/api/reviews/?reviewee=<id>` | Public | List reviews |
| `POST` | `/api/reviews/` | Authenticated | Leave a review (`reviewee`, `rating` 1–5, `title`, `comment`) |
| `DELETE` | `/api/reviews/<id>/` | Author | Delete own review |
| `GET` | `/api/messages/?with=<user_id>` | Authenticated | List messages (optionally filtered by conversation partner) |
| `POST` | `/api/messages/` | Authenticated | Send a message (`recipient`, `body`, optional `job`) |
| `GET` | `/api/messages/threads/` | Authenticated | Conversation threads with unread counts |
| `POST` | `/api/messages/mark-read/<user_id>/` | Authenticated | Mark partner's messages as read |

---

## 4. Step-by-Step Commands to Run

```powershell
# 1. Activate virtual environment
.\.venv\Scripts\Activate.ps1

# 2. Install dependencies (if setting up on a new machine)
pip install -r requirements.txt

# 3. Configure environment variables
Copy-Item .env.example .env

# 4. Run database migrations & seed demo data
python manage.py migrate
python manage.py seed_data

# 5. Run automated tests (web + REST API)
python manage.py test workbank api

# 6. Start the development server
python manage.py runserver 127.0.0.1:8000
```

Open:
- Website: `http://127.0.0.1:8000/`
- Browsable REST API: `http://127.0.0.1:8000/api/jobs/`
- Django Admin: `http://127.0.0.1:8000/admin/`
