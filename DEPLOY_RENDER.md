# Deploy This Dash App To Render

## 1. Push code to GitHub
From your project root:

```bash
git init
git add .
git commit -m "Dash dashboard ready for Render"
git branch -M main
git remote add origin <YOUR_GITHUB_REPO_URL>
git push -u origin main
```

If the repository already exists, just commit and push latest changes.

## 2. Deploy on Render (Blueprint)
1. Open Render dashboard.
2. Click `New` -> `Blueprint`.
3. Select your GitHub repo.
4. Render will detect `render.yaml`.
5. Confirm service creation.
6. Wait for build + deploy.

## 3. Verify
- Open the generated `onrender.com` URL.
- First load may take time on free tier because service can sleep.

## 4. Redeploy after updates
- Push to `main` branch.
- Render auto-deploys by default (`autoDeploy: true`).

## Troubleshooting
- Build fails on dependencies: check `requirements.txt` and re-deploy.
- App starts but returns 502/503: verify start command in Render logs:
  - `gunicorn app:server --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 120`
- Slow first request: expected on free tier cold start.
