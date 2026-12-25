# Expert Data Platform
Experts submit prompt and answer pairs, reviewers approve or reject them, and approved rows export as CSV.
Stack: FastAPI, SQLAlchemy, PostgreSQL, React, TypeScript.

## Run
Needs Python 3.10+, Node 20+ and Docker. Start from this folder.

    docker compose up -d
    cd backend && python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    export DATABASE_URL=postgresql+psycopg://postgres:localdev@localhost/experts
    export REVIEWER_EMAIL=reviewer@example.com REVIEWER_PASSWORD=change-me-123
    uvicorn main:app --reload

In a second terminal:

    cd frontend && npm install && npm run dev

Open http://localhost:5173

On Windows PowerShell, use $env:NAME="value" instead of export. Test with: pytest

## Limits
For local use. Not deployed; tokens do not expire and there is no rate limiting.
