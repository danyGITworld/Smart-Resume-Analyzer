# Smart Resume Analyzer (web app)

Flask version of the notebook. You upload a resume (PDF or DOCX), pick a role, and get a score, the keyword match, and a list of things to fix.

## Running locally

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then go to http://127.0.0.1:5000.

## Deploying on Render

1. Push the repo to GitHub.
2. Log in to https://render.com (GitHub login works).
3. Click New +, then Web Service, and connect the repo.
4. Set Root Directory to `webapp`. Render should pick up `render.yaml`. If it doesn't, use build command `pip install -r requirements.txt`, start command `gunicorn app:app`, and the Free plan.
5. Click Create Web Service. The first deploy takes a few minutes.

Like the notebook, it only uses regex and keyword matching. There's no ML model or external API.
