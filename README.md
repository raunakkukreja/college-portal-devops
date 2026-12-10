# College Student Marks & Academic Portal

A full-stack student portal (FastAPI + React) delivered through a complete DevOps pipeline:
multi-branch Git flow, pytest + Vitest suites, Postman/Newman API tests, GitHub Actions CI/CD
and Ansible deployment.

Students log in with their USN and see:

- **Marks**: course-wise CIE 1 (/25), CIE 2 (/25) and SEE (/50), total out of 100, percentage, letter grade, pass/fail, and SGPA per semester plus CGPA.
- **Attendance**: attended/total classes per course, percentage, and a **Shortage** badge below 75%.
- **Notices**: exam schedules, lab deadlines and other announcements.
- **Timetable**: weekly class timetable and the SEE exam timetable.

## Live demo

| | URL |
|---|---|
| **Web app** (Vercel) | https://college-portal-devops.vercel.app |
| **API** (Render) | https://college-portal-api-c9zf.onrender.com ([health](https://college-portal-api-c9zf.onrender.com/health) · [API docs](https://college-portal-api-c9zf.onrender.com/docs)) |

**Demo login:** USN `1MS23AI001`, password `1234`. `1MS23AI002` and `1MS23AI003` also work with `1234` (see [Demo accounts](#demo-accounts)).

> The API runs on Render's free tier, which sleeps after about 15 minutes without traffic. The first request after that can take 30–60 seconds, so wait if the first login is slow. Demo data is reset whenever the service restarts.

---

## Contents

1. [Repository structure](#repository-structure)
2. [Run locally](#1-run-locally)
3. [Branching model](#2-branching-model)
4. [Postman and Newman](#3-postman--newman)
5. [CI/CD and Ansible](#4-cicd-quality-gates--ansible)
6. [Reference](#reference)

## Repository structure

```
.
├── backend/                     FastAPI + SQLAlchemy (SQLite by default)
│   ├── app/
│   │   ├── main.py              routes: /health /auth/login /marks /attendance /notices /timetable
│   │   ├── grading.py           CIE/SEE totals, grades, pass/fail, SGPA/CGPA
│   │   ├── security.py          bcrypt password hashing, JWT issue/verify, auth guard
│   │   ├── db.py                engine (DATABASE_URL) + models
│   │   └── seed.py              demo students, courses, marks, attendance, notices, timetable
│   ├── tests/                   pytest: grading unit tests + API tests
│   ├── requirements.txt / requirements-dev.txt
│   └── Dockerfile               multi-stage, non-root, HEALTHCHECK
├── frontend/                    React + Vite SPA
│   ├── src/                     App, Login, views (Marks/Attendance/Notices/Timetable), tests
│   ├── nginx.conf               serves the SPA, proxies /api → backend
│   └── Dockerfile               multi-stage: node build → nginx
├── postman/                     collection + local/ci environments
├── ansible/
│   ├── inventory/hosts.ini      [dev] [staging] [production]
│   ├── group_vars/all.yml       shared variables
│   ├── templates/env.j2         per-environment .env
│   └── playbook.yml             install/verify Docker → copy → .env → compose up → health checks
├── .github/workflows/           ci-test.yml, deploy-staging.yml, deploy-production.yml
├── docker-compose.yml
└── .env.example
```

## Demo accounts

The database is created and seeded automatically when the backend starts (only if it's empty).

| USN          | Password      | Name         | What it shows                                    |
|--------------|---------------|--------------|--------------------------------------------------|
| `1MS23AI001` | `1234` | Aarav Sharma | High scorer, all courses passed                  |
| `1MS23AI002` | `1234` | Diya Patel   | Average marks, attendance shortage in CS403 (72.5%) |
| `1MS23AI003` | `1234` | Rohan Kumar  | Failed courses (backlogs), several shortages     |

> These are demo credentials. They are seeded in every environment, including production, so
> change `backend/app/seed.py` before exposing a real deployment.

### Grading rules (`backend/app/grading.py`)

| Rule | Value |
|------|-------|
| Total | CIE 1 (25) + CIE 2 (25) + SEE (50) = 100 |
| Pass | CIE 1 + CIE 2 ≥ 20 **and** SEE ≥ 18 **and** total ≥ 40 |
| Grades | O ≥ 90 (10) · A+ ≥ 80 (9) · A ≥ 70 (8) · B+ ≥ 60 (7) · B ≥ 55 (6) · C ≥ 50 (5) · P ≥ 40 (4) · F (0) |
| SGPA / CGPA | Σ(credits × grade point) / Σ credits, per semester / across all semesters. Failed courses count as 0. |
| Attendance shortage | < 75% |

---

## 1. Run locally

```bash
cp .env.example .env        # optional for local dev; the defaults work
```

### Option A: Docker Compose (recommended)

Requires Docker with the Compose plugin.

```bash
docker compose up -d --build
```

| URL | What |
|-----|------|
| http://localhost:8080 | Web app (nginx serves the SPA and proxies `/api` to the backend) |
| http://localhost:8000/health | Backend health check |
| http://localhost:8000/docs | Interactive API docs (Swagger UI) |

```bash
docker compose logs -f backend    # follow logs
docker compose down               # stop (add -v to also delete the SQLite volume)
```

### Option B: Standalone dev servers

Backend (Python 3.12+):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --env-file ../.env    # drop --env-file if you skipped .env
```

Frontend (Node 22):

```bash
cd frontend
npm ci
npm run dev        # http://localhost:5173, proxies /api → http://localhost:8000
```

### Run the tests

```bash
cd backend  && pytest -v                               # 29 unit + API tests
cd frontend && npm run lint && npm test && npm run build
```

### Configuration

All configuration comes from environment variables, and no secret is committed to the repo. See `.env.example`.

| Variable | Default | Notes |
|----------|---------|-------|
| `APP_ENV` | `development` | With `production`, the backend **refuses to start** unless `JWT_SECRET` is set (and is not `change-me`). |
| `JWT_SECRET` | random per process | Signs JWTs (HS256, 1 h expiry). Generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. |
| `DATABASE_URL` | `sqlite:///./portal.db` (container: `sqlite:////data/portal.db`) | Any SQLAlchemy URL. For Postgres, add a driver such as `psycopg[binary]` to `requirements.txt`. |
| `CORS_ORIGINS` | `http://localhost:5173` | Comma-separated list. Only needed when the SPA calls the API cross-origin. |
| `VITE_API_URL` | empty → `/api` | Build-time. Leave it empty to use the same-origin proxy (Vite in dev, nginx in Docker). |
| `BACKEND_PORT` / `FRONTEND_PORT` | `8000` / `8080` | Host ports published by Compose. |

---

## 2. Branching model

```
feature/<name> ──PR──▶ dev ──PR──▶ staging ──PR──▶ main
   (CI tests)      (CI tests)   (CI + image build     (CI + production
                                 + Ansible dry run)     Ansible deploy)
```

| Branch | Purpose | What runs on push |
|--------|---------|-------------------|
| `main` | Production. Protected: changes arrive only by PR from `staging`. | `deploy-production.yml`: full test suite, then build and Ansible deploy |
| `staging` | Pre-production with production-like settings | `deploy-staging.yml`: full test suite, then build/tag images and an Ansible `--check` |
| `dev` | Integration branch where finished features meet | `ci-test.yml` |
| `feature/<name>` | Short-lived, branched from `dev` (e.g. `feature/cie-see-marks`, `feature/attendance-notices`, `feature/postman-ci`) | `ci-test.yml` |

### One-time setup

```bash
git init -b main
git add . && git commit -m "Initial commit: college portal"
git branch staging && git branch dev
git remote add origin git@github.com:<you>/<repo>.git
git push -u origin main staging dev
```

### Day-to-day

```bash
# 1. start a feature from dev
git switch dev && git pull
git switch -c feature/attendance-notices

# 2. commit, push, open a PR into dev (CI must pass)
git push -u origin feature/attendance-notices
gh pr create --base dev --title "Attendance tracker + notices"

# 3. promote dev → staging (deploys to staging)
gh pr create --base staging --head dev --title "Release: promote dev to staging"

# 4. promote staging → main (deploys to production)
gh pr create --base main --head staging --title "Release: promote staging to production"

# 5. clean up
git branch -d feature/attendance-notices && git push origin --delete feature/attendance-notices
```

### Protect `main` (and `staging`)

In **Settings → Branches → Add rule**, require a pull request and the status checks
`Backend - pytest`, `Frontend - lint, test, build` and `API - Newman (Postman)`.
You can also use the CLI:

```bash
gh api -X PUT repos/<owner>/<repo>/branches/main/protection --input - <<'EOF'
{
  "required_status_checks": { "strict": true, "contexts": [
    "Backend - pytest", "Frontend - lint, test, build", "API - Newman (Postman)" ] },
  "enforce_admins": true,
  "required_pull_request_reviews": { "required_approving_review_count": 1 },
  "restrictions": null
}
EOF
```

---

## 3. Postman and Newman

| File | Purpose |
|------|---------|
| `postman/college-portal.postman_collection.json` | Collection v2.1 with `pm.test` assertions |
| `postman/local.postman_environment.json` | `base_url=http://localhost:8000` + demo student credentials |
| `postman/ci.postman_environment.json` | Same values, used by GitHub Actions |

What the collection checks (run it in order, because the valid login stores `{{auth_token}}`):

| Request | Assertions |
|---------|------------|
| `GET /health` | 200, `status === "ok"` |
| `POST /auth/login` (valid) | 200, `access_token` is a 3-part JWT, saved to `{{auth_token}}` |
| `POST /auth/login` (wrong password) | 401, no token |
| `GET /marks` (Bearer) | 200, every course has `cie1`, `cie2`, `see`, `total`, `status`; `total = cie1+cie2+see`; SGPA/CGPA present |
| `GET /marks` (no token) | 401 or 403 |
| `GET /attendance`, `/notices`, `/timetable` (Bearer) | 200, non-empty arrays (attendance also checks the shortage flag) |

### Postman Desktop

1. Start the backend (`docker compose up -d --build backend`, or uvicorn).
2. **Import** → select the three files in `postman/`.
3. Choose the **College Portal - Local** environment (top-right).
4. Right-click the collection → **Run collection** → **Run**.

### Newman CLI

```bash
docker compose up -d --build backend
npx newman run postman/college-portal.postman_collection.json \
  -e postman/local.postman_environment.json \
  --reporters cli,junit --reporter-junit-export newman-results.xml
```

Newman exits non-zero if any assertion fails, which is what fails the CI job.

---

## 4. CI/CD quality gates and Ansible

### Workflows

| Workflow | Trigger | Jobs |
|----------|---------|------|
| `ci-test.yml` | push to `feature/**`, `dev`; PRs into `feature/**`, `dev`, `staging`, `main`; also called by the deploy workflows | **backend** (pytest, JUnit artifact) and **frontend** (`npm ci`, lint, Vitest, build) in parallel → **api-tests**: `docker compose up -d --build backend`, wait for `/health`, run Newman, upload `newman-results.xml` |
| `deploy-staging.yml` | push to `staging` | `test` (calls `ci-test.yml`) → `deploy`: build and tag images `staging-<sha>`, `ansible-playbook --syntax-check`, `--limit staging --check --diff` |
| `deploy-production.yml` | push to `main` | `test` (calls `ci-test.yml`) → `deploy` (`needs: test`): build images `prod-<sha>`, then run the Ansible production playbook |

Gate summary: nothing deploys unless pytest, the frontend lint/tests/build and every Newman assertion pass.
A push to `staging` or `main` runs the full suite through `workflow_call`, so tests don't run twice.

**Secrets:** add `PROD_JWT_SECRET` under *Settings → Secrets and variables → Actions*. You can also
use the `production` environment, which lets you add required reviewers as a manual approval gate.
Without it, Ansible generates a random secret for the run.

> **Where production goes by default:** the inventory points `production` at
> `localhost`, so the deploy job deploys onto the GitHub runner itself and health-checks it.
> That proves the pipeline end to end with no cloud resources, but the runner is
> discarded afterwards. For a real server, see [Remote VMs](#remote-vms).

### Ansible

Ansible runs on Linux/macOS. On Windows, use WSL. Install it with `pip install ansible-core`.
The playbook only uses `ansible.builtin` modules.

What `ansible/playbook.yml` does on each target:

1. Optionally apt-installs `docker.io` + `docker-compose-v2` (`install_docker=true`), then verifies `docker compose` works.
2. Creates `~/college-portal/<env>/`, copies the app source, and renders `.env` from `templates/env.j2` (mode 0600; the diff is suppressed so the secret is never printed).
3. Runs `docker compose -p college-portal-<env> up -d --build --remove-orphans`.
4. Polls `http://localhost:<backend_port>/health` until `{"status":"ok"}` and checks the frontend returns 200.

Each environment gets its own host alias, compose project and ports, so all three can run side by side on one machine:

| Group | Host alias | Frontend | Backend |
|-------|------------|----------|---------|
| `dev` | `dev-local` | :8180 | :8100 |
| `staging` | `staging-local` | :8280 | :8200 |
| `production` | `production-local` | :8080 | :8000 |

```bash
# from the repo root
ansible-playbook -i ansible/inventory/hosts.ini ansible/playbook.yml --syntax-check

# dry run: shows what would change, starts nothing
ansible-playbook -i ansible/inventory/hosts.ini ansible/playbook.yml --limit staging --check --diff

# live deployment
ansible-playbook -i ansible/inventory/hosts.ini ansible/playbook.yml --limit staging

# production with a real secret and a specific image tag
JWT_SECRET='<strong secret>' IMAGE_TAG=v1.0.0 \
  ansible-playbook -i ansible/inventory/hosts.ini ansible/playbook.yml --limit production
```

Always pass `--limit`. Without it, the playbook deploys all three environments.

The JWT secret comes from the `JWT_SECRET` environment variable if set. Otherwise one is generated
once per environment and stored on the controller in `ansible/.secrets/` (gitignored), so re-runs
keep existing sessions valid.

#### Remote VMs

1. In `ansible/inventory/hosts.ini`, comment out the `*-local` line for the group and uncomment or edit the VM example (`ansible_host`, `ansible_user`, `ansible_ssh_private_key_file`, `install_docker=true`).
2. Make sure the SSH user can run Docker (it is in the `docker` group) and has passwordless sudo if `install_docker=true`.
3. To deploy from GitHub Actions, store the private key as a secret and add a step before the Ansible run that writes it to `~/.ssh/` and runs `ssh-keyscan` on the host.

---

## Reference

### API

| Method | Path | Auth | Response |
|--------|------|------|----------|
| GET | `/health` | none | `{"status":"ok"}` |
| POST | `/auth/login` | none | body `{"usn","password"}` → `{"access_token","token_type","student"}`, or 401 |
| GET | `/marks` | Bearer | `{"student", "courses":[{code,name,semester,credits,cie1,cie2,see,total,max_total,percentage,grade,grade_point,status}], "summary":{sgpa:[{semester,sgpa}],cgpa,percentage,credits_earned,backlogs}}` |
| GET | `/attendance` | Bearer | `[{code,name,attended,total,percentage,shortage}]` |
| GET | `/notices` | Bearer | `[{id,title,body,category,posted_on}]`, newest first |
| GET | `/timetable` | Bearer | `[{kind:"class"|"exam",day,start_time,end_time,course_code,course_name,room}]` |

Missing, malformed, expired or wrongly signed tokens get `401` with `WWW-Authenticate: Bearer`.

### Troubleshooting

- **Port already in use**: change `BACKEND_PORT`/`FRONTEND_PORT` in `.env`, or stop whatever holds 8000/8080.
- **Logged out after a backend restart in dev**: expected when `JWT_SECRET` is empty, because a new random secret is generated per process. Set one in `.env` to keep sessions.
- **Reset demo data**: `docker compose down -v` (container), or delete `backend/portal.db` (local).
- **Ansible ignores my `ansible.cfg` under WSL `/mnt/c`**: Ansible skips config files in world-writable directories. This repo doesn't need one, so always pass `-i ansible/inventory/hosts.ini`.
