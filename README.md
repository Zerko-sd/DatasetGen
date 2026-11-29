# DatasetGen

**AI Benchmark Task Factory** — Automatically generates high-quality benchmark tasks for evaluating coding agents using local Ollama LLMs.

## Architecture

```
User provides a topic (e.g. "docker", "python", "kubernetes")
    ↓
TaskGenerator Agent     → generates a realistic engineering task
    ↓
SolutionGenerator Agent → writes a reference implementation
    ↓
TestGenerator Agent     → creates comprehensive pytest tests
    ↓
Validator               → runs solution + tests in Docker sandbox
    ↓  (retry if tests fail)
Reviewer Agent          → evaluates benchmark quality (score 0-10)
    ↓
Database                → persists everything to PostgreSQL
```

## Quick Start

### Prerequisites
- Python 3.13+
- [Ollama](https://ollama.ai/) running locally with `qwen3.5:9b`
- Docker Desktop

### Setup

```bash
# Install dependencies
uv sync --extra dev

# Copy environment config
cp .env.example .env

# Start PostgreSQL
docker compose up -d

# Build the sandbox image
docker build -f Dockerfile.sandbox -t datasetgen-sandbox .

# Run the API
uv run uvicorn datasetgen.api.main:app --reload
```

### Generate a benchmark task

```bash
curl -X POST http://localhost:8000/pipeline/run \
  -H "Content-Type: application/json" \
  -d '{"topic": "python", "difficulty": "Hard"}'
```

### API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/health` | Service health check |
| `POST` | `/pipeline/run` | Trigger full pipeline |
| `GET` | `/tasks` | List all tasks |
| `GET` | `/tasks/{id}` | Get task with all artifacts |
| `DELETE` | `/tasks/{id}` | Delete a task |
| `GET` | `/tasks/{id}/export` | Export as benchmark JSON |

## Project Structure

```
datasetgen/
├── api/            # FastAPI application + routes
├── agents/         # 5 independent agents
├── clients/        # Ollama HTTP client
├── database/       # PostgreSQL ORM + CRUD
├── pipeline/       # Pipeline orchestrator
├── prompts/        # Markdown prompt templates
└── sandbox/        # Docker execution environment
```

## Running Tests

```bash
uv run python -m pytest tests/ -v
```

## Models

Tested with:
- `qwen3.5:9b` (recommended)
- `tinyllama:latest` (fast but lower quality)
