# Student Management System (SMS)

A deployable BCA project starter using:
- Frontend: HTML, CSS, JavaScript, Bootstrap 5
- Backend: Python + Flask REST API
- Database: PostgreSQL in production; SQLite for local development
- Authentication: JWT + role-based access

## Project structure

```text
Student_Management_System/
├── backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env.example
│   └── Procfile
└── frontend/
    ├── index.html
    ├── css/style.css
    └── js/config.js
    └── js/app.js
```

## 1. Run locally

Install Python 3.10+.

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
python app.py
```

The API runs at `http://127.0.0.1:5000`.

Open `frontend/index.html` with VS Code Live Server. Set `API_BASE_URL` in
`frontend/js/config.js` to `http://127.0.0.1:5000/api`.

## 2. Create the first admin

After starting the backend, run:

```bash
python app.py --create-admin
```

Default bootstrap account:
- Email: `admin@example.com`
- Password: `ChangeMe123!`

Change the password immediately after first login. This command only creates
the account if it does not already exist.

## 3. Deploy backend on Render

1. Push this project to GitHub.
2. Create a new **Web Service** on Render and select the repository.
3. Set **Root Directory** to `backend`.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Add environment variables:
   - `SECRET_KEY`: long random secret
   - `JWT_SECRET_KEY`: another long random secret
   - `DATABASE_URL`: Supabase PostgreSQL connection string
   - `FRONTEND_ORIGINS`: your GitHub Pages origin, e.g. `https://YOURNAME.github.io`
7. Deploy, then copy the Render service URL.

For Supabase, use the PostgreSQL connection string from Project Settings →
Database. If the provider gives `postgres://`, this app normalizes it.

## 4. Deploy frontend on GitHub Pages

1. In `frontend/js/config.js`, replace the API URL with your Render URL:
   `https://YOUR-SERVICE.onrender.com/api`
2. Commit and push the project.
3. In GitHub repository Settings → Pages, choose the branch and `/frontend`
   folder (or publish the frontend folder using a separate `gh-pages` branch).
4. Your site will be available at the GitHub Pages URL.

## Important security and project notes

- Never put database credentials, Flask secrets, or JWT secrets in frontend files.
- Set `FRONTEND_ORIGINS` to your exact GitHub Pages origin. For a project site,
  the origin is still `https://YOURNAME.github.io` (not the repository path).
- This is a functional academic starter, not a certified production SIS.
  Before real student data is used, add HTTPS-only cookie/token policies,
  audit logging, backups, rate limiting, stronger account provisioning,
  data-retention controls, and thorough security testing.
- The chat module uses polling when the chat panel is open.
- Student/teacher accounts are created by an administrator in the Users area
  through the API. Never allow public registration into privileged roles.
