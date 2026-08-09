# FIT5120 Onboarding Project - Local Integration Test

This branch contains the current Sensory Routes frontend and FastAPI backend
in one checkout for local integration testing.

```text
.
├── backend/   # FastAPI mock API and backend tests
└── frontend/  # Vue application and frontend tests
```

## Run locally

Start the backend in one terminal:

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn --env-file .env app.main:app --reload
```

The API runs at `http://localhost:8000/api` and its API documentation is at
`http://localhost:8000/docs`.

Start the frontend in a second terminal:

```bash
cd frontend
npm ci
cp .env.example .env.local
npm run dev
```

The frontend template in this branch enables real local API calls to
`http://localhost:8000/api`. Open the Vite URL shown in the terminal, normally
`http://localhost:5173/`.

Run tests with `pytest` in `backend/` and `npm test` in `frontend/`.

Local `.env` files, Python virtual environments, and `node_modules` are not
committed. See each folder's README for its component-specific details.
