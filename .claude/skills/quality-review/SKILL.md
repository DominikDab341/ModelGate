---
name: quality-review
description: Review ModelGate changes for design quality (SOLID, DRY, KISS) and FastAPI practices. Use when the user asks for a quality or design review.
---

Review uncommitted changes, including untracked files, or the last commit
if there are none.
If the user names a commit or file, review that instead.
Read the changed files in full and AGENTS.md. Do not change any files.

## Design

- KISS: needless abstraction, layers or configuration for future needs.
- DRY: duplicated knowledge or rules, not merely similar-looking lines.
- SOLID: mixed responsibilities; provider details leaking outside
  adapters; adding a provider requiring edits in unrelated places.
- When principles conflict, prefer KISS. Do not suggest an abstraction
  with only one use.

## FastAPI

- No blocking I/O inside `async def`.
- Shared HTTPX client managed by lifespan, not one per request:
  `httpx.Client` for `def` endpoints, `httpx.AsyncClient` for `async def`.
  Do not suggest switching to async without a concrete need.
- `Depends` for shared resources, so tests can override them.
- Pydantic models validate input and define the response.
- Thin endpoints; provider logic stays in adapters.
- Correct status codes; no internal details in error responses.

## Report

For each finding: file and line, the principle, the concrete problem
it causes, and the smallest fix. Order by impact.
List problems introduced by the reviewed change first. Put problems that
existed before it in a separate section.
Skip style issues covered by Ruff. Skip findings with no real consequence.
If the code is fine, say so instead of inventing findings.

Bugs and security belong to `/code-review` and `/security-review`; do not
run them or hunt for such issues here. If you notice a serious one anyway,
mention it briefly in a separate section.
