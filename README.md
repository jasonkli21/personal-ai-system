# Personal AI System

Personal AI System is an open-source project for building personal assistants
and adding AI capabilities to existing applications. It includes a web chat
client, an API, and optional tools for working with personal context and
research sources.

The project is under active development. The quick start uses a simulated
model and requires no provider credentials. Use synthetic data for local
development. See [current status and release readiness](docs/current-state.md)
for the capabilities available in each environment.

## What is here

- **Chat** with streaming replies, saved conversations, and the ability to edit
  a message or retry a reply.
- **Memory, retrieval, and research** for working with saved context and
  producing source-grounded responses. These features are optional and
  disabled in the quick start.
- **Application integrations** through a versioned HTTP API and a Python SDK.
  Explore the independent Reading Logbook example or the optional Travel,
  Shopping, Finance, and Health reference apps.
- **MCP and ChatGPT Sites previews** for trying read-only context tools with
  synthetic data.

## Quick start with local stores

You’ll need Git, Make, Python 3.11+, [uv](https://docs.astral.sh/uv/) 0.11.13,
and Docker with Compose. For the web client, install Node.js 22 and pnpm 11.19.0.

Clone the repository and start the API with local Postgres and DynamoDB:

```sh
git clone https://github.com/jasonkli21/personal-ai-system.git
cd personal-ai-system
cp backend/.env.example backend/.env
(cd backend && uv sync --locked --extra dev --group build)
make persistence-up
make persistence-ready persistence-bootstrap
(cd backend && .venv/bin/python -m uvicorn personal_ai.main:app --reload --port 8002)
```

Check the API with `curl --fail http://localhost:8002/health`.

From the repository root in a second terminal, prepare the web client:

```sh
cd frontend
cp .env.local.example .env.local
pnpm install --frozen-lockfile
```

Set `API_BASE_URL=http://localhost:8002` in `frontend/.env.local`, run
`pnpm dev` from `frontend/`, and open <http://localhost:3000>. When you’re
finished, stop the two development servers and run `make persistence-down`
from the repository root.

## Development checks

Run these commands from the repository root after installing the locked
dependencies. The offline backend tests require a checkout without local
runtime settings in `.env` or `backend/.env`.

```sh
make backend-lint backend-test-offline
make frontend-lint frontend-typecheck frontend-test frontend-build
```

See [Contributing](CONTRIBUTING.md) for focused checks and development guidance.

## Documentation

| I want to… | Start here |
| --- | --- |
| Develop or troubleshoot locally | [Local storage setup](docs/local-persistence.md) |
| Build an independent client | [Consumer API](docs/platform-independence/consumer-v1.md), [Python SDK](sdk/python/README.md), [Reading Logbook example](examples/reading-logbook/README.md) |
| Explore optional integrations | [Reference apps](reference-apps/README.md), [MCP context adapter](adapters/mcp_context/README.md), [ChatGPT Sites preview](integrations/chatgpt_sites/README.md) |
| Find code and project documentation | [Documentation](docs/README.md), [code map](docs/codemap.md) |

## Contributing, security, and license

Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting changes. For
vulnerability reporting, see [SECURITY.md](SECURITY.md). The project is
licensed under the [Apache License 2.0](LICENSE).
