# Smart Resume Analyzer

My AI capstone project. It reads a resume (PDF or DOCX), gives it a score out of 100, checks it against keywords for a job role, and suggests what to fix.

There are two versions of the same logic:

- `notebook/` is a Google Colab notebook that runs the analysis step by step.
- `webapp/` is a Flask app of the same thing, deployed on Render. Setup steps are in [webapp/README.md](./webapp/README.md).

## How it works

1. Reads the text out of the uploaded PDF or DOCX.
2. Scores the resume out of 100 based on contact details, which sections it has, and how long it is.
3. Compares the text with a keyword list for the chosen role (Data Analyst, Web Developer, AI Engineer or Cloud Engineer).
4. Lists suggestions based on what's missing.
5. Shows two charts: the score breakdown and the keyword match.
