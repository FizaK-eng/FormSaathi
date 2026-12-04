# FormSaathi

Run `python webapp.py`, then visit http://127.0.0.1:8765. The existing `python formsaathi.py --help` CLI remains unchanged. The web app stores separate browser student IDs and drafts in `~/.formsaathi-web.sqlite3`; the CLI uses its existing database. The local server is intended for one trusted computer and is not an authenticated multi-user deployment.

Practice checklists are local examples, not Gemini output or eligibility decisions. HEC instructions are general and university-specific details must be confirmed. The MEXT 2027 intake is archived practice. Five other routes start with the existing catalog guidance; provide the current intake's official instructions for review.

For PDF extraction and live Vertex AI review, install `python -m pip install -r requirements.txt`. Configure Google Cloud Application Default Credentials outside this repository, enable Vertex AI for a project, and set `GOOGLE_CLOUD_PROJECT` and optionally `GOOGLE_CLOUD_LOCATION` (default `global`) and `GEMINI_MODEL` (default `gemini-2.5-flash`). Do not commit credentials or account details. Uploaded PDFs must contain extractable text. Public-link fetching does not support redirects; paste a final public link or source text.
