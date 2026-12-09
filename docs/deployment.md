# Streamlit Deployment

The supported app is `python_rag/guide_app.py`. It loads the checked source
records, builds a local FAISS index, and uses Groq to select supporting evidence.
No hosted vector database or JavaScript backend is required.

## Deploy

1. Sign in to Streamlit Community Cloud with the account that owns this repository.
2. Select **Create app**, then choose `Owaiskhan3320/citation-grounded-legal-rag`.
3. For a new deployment, select `main` and `python_rag/guide_app.py`.
4. In **Advanced settings**, choose Python 3.12 and add `GROQ_API_KEY` to Secrets.
   Keep the full key private. Do not put it in GitHub, screenshots or source files.
5. Deploy and wait for dependencies to install. The first legal question may take
   longer while MiniLM loads; subsequent questions reuse the cached pipeline.

Streamlit discovers the adjacent `python_rag/requirements.txt`. Do not deploy the
separate `smoke_app.py` as the public guide; it is only a retrieval diagnostic.
Without a Groq key, the guide labels retrieved excerpts as candidates instead
of displaying a verified answer.

## Update the existing demo

The existing public URL follows `feat/python-retrieval`. Keep its GitHub
coordinates unchanged to preserve the URL. After merging a tested change into
`main`, fast-forward the deployed branch:

```powershell
git switch main
git pull --ff-only origin main
git push origin main:refs/heads/feat/python-retrieval
```

Do not force-push. If the deployed branch has diverged, review the differences
first. Streamlit rebuilds when its tracked branch or dependencies change.
Reboot from the app's management menu if a saved secret change is not reflected.

## Optional monitoring

LangSmith tracing is disabled unless explicitly enabled. Follow
[monitoring setup](observability.md) for the US endpoint, metadata-only logging,
free-account limits and the distinction between estimated cost and a bill.
Keep the existing Groq secret when adding monitoring settings.

## Before publishing

```powershell
python -m pip install -r python_rag/requirements.txt -r requirements-dev.txt
python scripts/validate_corpus.py
python -m unittest discover -s tests -v
python -m unittest discover -s python_rag/tests -v
python -m ruff check python_rag scripts tests --select E9,F63,F7,F82
python -m py_compile python_rag/guide_app.py
```

Tests mock providers and do not download embedding models. On the hosted app,
check a supported question, an unsupported question and a follow-up. Confirm
that source links remain visible and **New chat** clears the current session.

Community Cloud can sleep after inactivity; this is not a 24/7 availability
guarantee. If the wake screen appears, use its wake button and wait for startup.
The app is a research guide, not legal advice or a complaint-filing service.
