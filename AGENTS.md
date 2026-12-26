# ModelGate

A REST API gateway for AI models: it checks team permissions, forwards the prompt
to a provider, returns a unified response format and records the cost.
A learning and portfolio project that runs locally in Docker.

## Status

- **Stage 1 of 3 (current, in progress):** gateway calling the Gemini API
  through HTTPX (no SDK), one model, no database or team API keys.
- Stage 2: mock-provider container as the second provider (model `demo`), and adapters.
- Stage 3: PostgreSQL, teams, usage history and costs.

Do not add anything from later stages or extensions (e.g. Redis, RabbitMQ) unless asked.

## Stack and commands

Python 3.13, FastAPI, HTTPX, uv.

- `uv sync`: install dependencies
- `uv add <package>`: add a dependency (do not use pip)
- `docker compose up --build`: run the gateway at http://127.0.0.1:8000 (starts without `GEMINI_API_KEY`, but Gemini calls need it in `.env`)

## Rules

Apply each rule once its stage is reached.

- Each provider's format is translated by its own adapter; the client always gets `answer`.
- Every provider call has a timeout; when it is exceeded, return 504.
- Disallowed model: return 403 before the request reaches the provider.
- Use `Decimal` for money, never `float`.
- Never store or log prompts, responses or API keys.
- Read provider API keys only from environment variables (local `.env`, never committed).
- Tests (Pytest) never call a paid API or need a real key: use `httpx.MockTransport`,
  or the mock provider from stage 2.

## Collaboration

- Reply in the language the user writes in.
- Do not run `git commit` or `git push`. Leave changes in the working tree;
  the project author commits them. You may suggest a commit message.
- Commit messages are in English and follow Conventional Commits: `feat:`, `fix:`, `chore:`.
- Write code in English.
- Do not add comments or docstrings to code unless asked.
- Keep changes small, one topic at a time.
- Agree on new dependencies and architecture changes first, unless the request calls for them.
  Pytest, Ruff and pre-commit are already approved as dev dependencies.
- Tell instructions, reviews and questions apart, and do not ask which one is meant:
  - Instruction ("implement", "add", "fix", "zaimplementuj", "dodaj", "napraw", "zrób"):
    write working code, including core logic, then briefly explain the key decisions.
  - Review ("review", "check", "zrób review", "sprawdź"): report findings,
    but do not change any files.
  - Question ("how", "why", "explain", "jak", "dlaczego", "wyjaśnij"): explain,
    with a short example if useful, but do not change any files.

## Before you call a task done

- Run what you changed and report the result. If something could not be checked, say so.
- Add a test for new behavior, including the error path (e.g. timeout, 403).
- Do not weaken or delete tests just to make them pass.
