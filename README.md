# Iterative Idea Polisher

FastAPI service that improves a rough idea through an air-gapped LLM pipeline. Each step is a fresh, stateless model call; the only durable handoff between stages is the `tracking_id` used to fetch state from the database.

## Why Air-Gap?

Long LLM conversations can become biased by their own prior edits and justifications. This pipeline avoids that by making every audit and polish operation a fresh call with no chat history. The database is the source of truth, and the model only sees the exact text or text-plus-suggestions required for that stage.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

The default provider is deterministic and requires no API key:

```bash
LLM_PROVIDER=fake
DATABASE_URL=sqlite+aiosqlite:///./pipeline.db
MAX_ITERATIONS=8
```

To use OpenAI:

```bash
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
MAX_ITERATIONS=8
```

## API

### Start

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/pipeline/start \
  -H "Content-Type: application/json" \
  -d '{"text":"  app that helps teams pick better product ideas  "}'
```

Example response:

```json
{"tracking_id":"4f0c17d8-90e3-45af-bc53-9a52e3f6e1e1"}
```

### Audit

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/pipeline/audit/4f0c17d8-90e3-45af-bc53-9a52e3f6e1e1
```

Example response:

```json
{
  "tracking_id": "4f0c17d8-90e3-45af-bc53-9a52e3f6e1e1",
  "suggestions": [
    "End the idea with clear punctuation.",
    "Add enough detail to make the idea concrete.",
    "State the user benefit explicitly."
  ],
  "needs_polish": true
}
```

### Finalize

```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/pipeline/finalize/4f0c17d8-90e3-45af-bc53-9a52e3f6e1e1
```

Example response:

```json
{
  "tracking_id": "4f0c17d8-90e3-45af-bc53-9a52e3f6e1e1",
  "final_text": "app that helps teams pick better product ideas. It explains the target user, the core workflow, and the expected outcome. Benefit: it makes the idea easier to evaluate, prioritize, and turn into a useful product.",
  "iteration_count": 1,
  "summary": "Converged after 1 polish iteration(s)."
}
```

## What I Observed

With the fake provider, the loop converges quickly because the suggestions are concrete and the polish step satisfies them in one pass. With a real LLM, convergence should still usually be fast for simple ideas, but quality may plateau or drift if the audit prompt is too broad. Stateless refinement is useful because every audit re-judges the latest text from a clean context, but it does not prove the result is better by itself.

## How To Judge Final Quality

After the pipeline stops, compare the original and final versions with a rubric: clarity, specificity, user benefit, actionability, and concision. For stronger validation, run a blind A/B human review or use a separate evaluator model that never participated in the polish loop. Also track objective signals such as word count, readability, presence of target user, problem, solution, and benefit.

## Tests

```bash
pytest
```

Covered scenarios:

- Start normalizes whitespace and returns a UUID.
- Blank input returns `422`.
- Unknown tracking IDs return `404`.
- Audit persists suggestions and sets `needs_polish`.
- Finalize converges when suggestions disappear.
- Finalize stops at `max_iterations` if suggestions never disappear.
- Text versions and audit rows are persisted.
