# Deployment Guide

## 1. Local / single-host (docker-compose)

```bash
cp .env.example .env
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
# paste into ENCRYPTION_KEY, set a strong SECRET_KEY
docker compose up --build -d
```

Services: `db` (Postgres), `backend` (FastAPI:8000), `frontend` (nginx:5173→80).
The backend runs `alembic upgrade head` on start.

## 2. Environment variables

See `.env.example`. Critical for production:

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | JWT signing — long random string |
| `ENCRYPTION_KEY` | Fernet key for API-token encryption (rotating it invalidates stored tokens) |
| `AUTO_TRADING_ENABLED` | Master kill-switch for live orders (keep `false` until ready) |
| `DERIV_DEMO_ONLY` | When `true`, only virtual accounts can be linked |
| `DERIV_APP_ID` | Your registered Deriv app id |
| `POSTGRES_*` / `DATABASE_URL` | Database connection |

## 3. AWS reference architecture

```
Route 53 ─► CloudFront ─► S3 (frontend static build)
                       └► ALB ─► ECS Fargate (backend) ─► RDS PostgreSQL
                                         │
                                         └► Secrets Manager (SECRET_KEY, ENCRYPTION_KEY, Deriv app id)
```

### Frontend (S3 + CloudFront)
```bash
cd frontend
VITE_API_BASE_URL=https://api.your-domain.com npm run build
aws s3 sync dist/ s3://your-frontend-bucket --delete
aws cloudfront create-invalidation --distribution-id <ID> --paths "/*"
```

### Backend (ECR + ECS Fargate)
```bash
cd backend
aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <acct>.dkr.ecr.<region>.amazonaws.com
docker build -t deriv-ai-backend .
docker tag deriv-ai-backend:latest <acct>.dkr.ecr.<region>.amazonaws.com/deriv-ai-backend:latest
docker push <acct>.dkr.ecr.<region>.amazonaws.com/deriv-ai-backend:latest
```
- Run the task with the env vars above (pull secrets from AWS Secrets Manager).
- Put an ALB in front; enable WebSocket support (default on ALB) for `/ws/*`.
- Point the service at an **RDS PostgreSQL** instance via `DATABASE_URL`.

### Database
- Use RDS PostgreSQL 16. Migrations run automatically on container start, or run
  `alembic upgrade head` as a one-off ECS task during deploy.

## 4. Production checklist

- [ ] Strong `SECRET_KEY` and a securely stored `ENCRYPTION_KEY` (Secrets Manager).
- [ ] `AUTO_TRADING_ENABLED=false` until live trading is explicitly reviewed.
- [ ] TLS everywhere (CloudFront / ALB ACM certs).
- [ ] Restrict CORS (`cors_origins`) to your real frontend origin.
- [ ] RDS automated backups + Multi-AZ.
- [ ] Centralised logs (CloudWatch) and alerts on `audit_logs` anomalies.
- [ ] Rotate Deriv API tokens periodically; revoke on user logout if required.
```
