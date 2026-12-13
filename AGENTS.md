# Hotel Housekeeping

This repository is a small, phone-first hotel housekeeping product. Rooms are grouped by occupied, dirty, and ready status. Staff can inspect a room, assign a cleaner, complete cleaning, and check a guest out. Checkout makes the room dirty and creates a cleaning task; completing that task makes the room ready. Guest requests are interpreted by an LLM into room tasks or notes, with unclear requests and failures sent to staff review so nothing is silently lost or invented. The demo will contain 10 fictional rooms, including 101, 102, and 103. Later stretch goals include handling duplicate or out-of-order booking events and showing today's arrivals first.

## Stack

- Backend: Python 3.11+, FastAPI, Pydantic v2, pydantic-settings, SQLAlchemy 2.0, SQLite by default through `DATABASE_URL` with portable queries, google-genai, pytest, and Ruff.
- Frontend: React, strict TypeScript, Vite, Tailwind CSS, TanStack Query, React Router, and lucide-react.
- Do not add login, Redis, WebSockets, LangChain, Next.js, Docker, or deployment configuration.

## Working rules

- Keep it simple. Prefer readable code that can be explained and changed in an interview.
- Do not add a dependency without saying why it is needed.
- Put business rules in a service layer, not in route handlers or React components.
- Never commit secrets.
- Check the current official documentation before using a library API you are unsure of.
- Run tests and lint before saying a task is done.
- Report anything unfinished honestly.
