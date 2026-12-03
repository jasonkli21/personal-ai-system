.PHONY: adaptive-routing-eval memory-optimization-eval planning-eval cascade-eval research-eval retrieval-eval decision-eval domain-eval iterative-research-eval itinerary-proposal-eval quota-scarcity-eval memory-lifecycle-eval memory-eval context-eval context-plan-eval backend-test backend-lint backend-build frontend-test frontend-lint frontend-typecheck frontend-build run-backend run-frontend persistence-up persistence-down persistence-ready persistence-bootstrap persistence-clean persistence-test-up persistence-test-down persistence-test
.DEFAULT_GOAL := backend-test

.PHONY: memory-task-eval memory-knowledge-eval memory-knowledge-causal-eval

PLATFORM_PYTHON := backend/.venv/bin/python
UV ?= uv

.PHONY: check test eval release-check
check: backend-lint backend-typecheck backend-maintained-lint naming-policy-check source-contract-check

test: backend-test-offline

eval: hermetic-capability-check

release-check: release-profile-check sdk-install-check consumer-contract-check

memory-knowledge-eval:

	cd backend && python -m personal_ai.evaluation.memory_knowledge

memory-knowledge-causal-eval:

	cd backend && python -m personal_ai.evaluation.memory_knowledge_consumer

memory-task-eval:

	cd backend && python -m personal_ai.evaluation.memory_task_baseline

.PHONY: integrated-verification backend-test-offline

.PHONY: naming-policy-check
naming-policy-check:
	$(PLATFORM_PYTHON) -I backend/scripts/naming_policy_check.py
	$(PLATFORM_PYTHON) -I -m unittest discover -s backend/scripts -p test_naming_policy_check.py

.PHONY: source-contract-check
source-contract-check:
	$(PLATFORM_PYTHON) -I backend/scripts/source_contract_check.py --check

.PHONY: memory-context-utility-check
memory-context-utility-check:
	$(PLATFORM_PYTHON) -m ruff check experiments/memory/context_utility
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q experiments/memory/context_utility/test_comparison.py experiments/memory/context_utility/test_controls.py

.PHONY: real-task-eval
real-task-eval:
	$(PLATFORM_PYTHON) -m personal_ai.evaluation.real_tasks $(REAL_TASK_FLAGS)

integrated-verification:

	cd backend && python -m personal_ai.evaluation.verification

backend-test-offline:

	@test ! -f .env && test ! -f backend/.env || { echo "Use a checkout without local .env files"; exit 2; }
	cd backend && env -i PATH="$$PATH" TMPDIR="$${TMPDIR:-/tmp}" LITELLM_LOCAL_MODEL_COST_MAP=True \
	  PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 $(abspath $(PLATFORM_PYTHON)) -m pytest -p anyio.pytest_plugin \
	    -m 'not persistence_integration and not cloud_smoke' \
	    --ignore=tests/test_gemini_manual.py --ignore=tests/test_context_manual.py $(BACKEND_TEST_ARGS)

adaptive-routing-eval:

	cd backend && python -m personal_ai.evaluation.adaptive_routing

backend-build:

	cd backend && $(UV) build --no-build-isolation --python .venv/bin/python

frontend-build:

	cd frontend && pnpm run build

backend-test:

	cd backend && python -m pytest

backend-lint:

	cd backend && $(abspath $(PLATFORM_PYTHON)) -m ruff check .

.PHONY: backend-typecheck backend-maintained-lint backend-test-focused
backend-typecheck:
	cd backend && $(abspath $(PLATFORM_PYTHON)) -m mypy

backend-maintained-lint:
	cd backend && $(abspath $(PLATFORM_PYTHON)) -m ruff check --extend-select B src/personal_ai/applications/registry.py src/personal_ai/applications/http.py
	cd backend && $(abspath $(PLATFORM_PYTHON)) -m ruff format --check src/personal_ai/applications/registry.py src/personal_ai/applications/http.py

backend-test-focused:
	@test -n "$(BACKEND_TEST_ARGS)" || { echo "Set BACKEND_TEST_ARGS to a path under backend/tests"; exit 2; }
	$(MAKE) backend-test-offline

frontend-test:

	cd frontend && pnpm run test

frontend-lint:

	cd frontend && pnpm run lint

frontend-typecheck:

	cd frontend && pnpm run typecheck

run-backend:

	cd backend && python -m uvicorn personal_ai.main:app --reload --port 8000

run-frontend:

	cd frontend && pnpm run dev

context-eval:

	cd backend && python -m personal_ai.evaluation.context

planning-eval:

	cd backend && python -m personal_ai.evaluation.planning

context-plan-eval:

	cd backend && python -m personal_ai.evaluation.context_planner

memory-eval:

	cd backend && python -m personal_ai.evaluation.memory

memory-optimization-eval:

	cd backend && python -m personal_ai.evaluation.memory_optimization

memory-lifecycle-eval:

	cd backend && python -m personal_ai.evaluation.memory_lifecycle

research-eval:

	cd backend && python -m personal_ai.evaluation.research

retrieval-eval:

	cd backend && python -m personal_ai.evaluation.retrieval

decision-eval:

	cd backend && python -m personal_ai.evaluation.decision

domain-eval:
	cd backend && python -m personal_ai_reference_apps.evaluation.domain

iterative-research-eval:
	cd backend && python -m personal_ai.evaluation.iterative_research

itinerary-proposal-eval:
	cd backend && python -m personal_ai_reference_apps.evaluation.itinerary_proposals

quota-scarcity-eval:
	cd backend && python -m personal_ai.evaluation.quota_scarcity

persistence-up:
	docker compose -f docker-compose.persistence.yml up -d --wait postgres dynamodb-local

persistence-down:
	docker compose -f docker-compose.persistence.yml down

persistence-ready:
	cd backend && PERSISTENCE_POSTGRES_DSN='postgresql://personal_ai:personal_ai_local_only@127.0.0.1:54329/personal_ai' DYNAMODB_LOCAL_ENDPOINT='http://127.0.0.1:8000' AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local AWS_DEFAULT_REGION=us-east-1 $(abspath $(PLATFORM_PYTHON)) -m personal_ai.persistence.local_stack ready

persistence-bootstrap:
	cd backend && PERSISTENCE_POSTGRES_DSN='postgresql://personal_ai:personal_ai_local_only@127.0.0.1:54329/personal_ai' DYNAMODB_LOCAL_ENDPOINT='http://127.0.0.1:8000' AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local AWS_DEFAULT_REGION=us-east-1 $(abspath $(PLATFORM_PYTHON)) -m personal_ai.persistence.local_stack bootstrap

persistence-clean:
	docker compose -f docker-compose.persistence.yml down -v

persistence-test-up:
	docker compose -f docker-compose.persistence.yml --profile integration up -d --wait postgres-test dynamodb-local-test

persistence-test-down:
	docker compose -f docker-compose.persistence.yml --profile integration stop postgres-test dynamodb-local-test
	docker compose -f docker-compose.persistence.yml --profile integration rm -f postgres-test dynamodb-local-test

persistence-test:
	cd backend && PERSISTENCE_TEST_POSTGRES_DSN='postgresql://personal_ai:personal_ai_test_only@127.0.0.1:54330/personal_ai_test' PERSISTENCE_TEST_DYNAMODB_ENDPOINT='http://127.0.0.1:8001' AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local AWS_DEFAULT_REGION=us-east-1 python -m pytest -m persistence_integration tests/persistence

cascade-eval:
	cd backend && python -m pytest tests/test_cascade_evaluation.py -q -s

.PHONY: memory-control-eval
memory-control-eval:
	cd backend && python -m personal_ai.evaluation.memory_control

.PHONY: reference-build platform-independence-check

reference-build:
	cd reference-apps && $(UV) build --no-build-isolation --python ../backend/.venv/bin/python

platform-independence-check: backend-build reference-build
	$(PLATFORM_PYTHON) backend/scripts/platform_dependency_inventory.py --check
	$(PLATFORM_PYTHON) backend/scripts/core_evaluation_probe.py
	$(PLATFORM_PYTHON) backend/scripts/package_isolation_checks.py

.PHONY: consumer-build consumer-contract-check
consumer-build: backend-build reference-build
	cd examples/reading-logbook/client && $(UV) build --no-build-isolation --python ../../../backend/.venv/bin/python
	cd examples/reading-logbook/host && $(UV) build --no-build-isolation --python ../../../backend/.venv/bin/python

consumer-contract-check: consumer-build
	$(PLATFORM_PYTHON) backend/scripts/platform_dependency_inventory.py --check
	$(PLATFORM_PYTHON) backend/scripts/core_evaluation_probe.py
	$(PLATFORM_PYTHON) backend/scripts/consumer_contract_check.py --check
	$(PLATFORM_PYTHON) backend/scripts/consumer_artifact_checks.py

.PHONY: provider-isolation-check
provider-isolation-check:
	$(PLATFORM_PYTHON) backend/scripts/provider_isolation_checks.py

.PHONY: consent-check
consent-check:
	$(PLATFORM_PYTHON) backend/scripts/profile_consent_checks.py

.PHONY: retrieval-security-check
retrieval-security-check:
	$(PLATFORM_PYTHON) backend/scripts/consumer_contract_check.py --check
	$(PLATFORM_PYTHON) backend/scripts/retrieval_safety_checks.py

.PHONY: offline-benchmark-check
offline-benchmark-check: consumer-build
	$(PLATFORM_PYTHON) backend/scripts/offline_benchmark_checks.py
	$(PLATFORM_PYTHON) backend/scripts/installed_offline_benchmark_checks.py

.PHONY: installed-core-smoke standalone-consumer-smoke
installed-core-smoke:
	$(PLATFORM_PYTHON) -E -s backend/scripts/installed_core_smoke.py $(CORE_SMOKE_FLAGS)

standalone-consumer-smoke:
	$(PLATFORM_PYTHON) -E -s backend/scripts/installed_core_smoke.py --consumer $(CORE_SMOKE_FLAGS)

.PHONY: cloud-plan-check
CLOUD_PLAN_MANIFEST ?= infrastructure/gcp/cloud-plan.example.json
export CLOUD_PLAN_MANIFEST CLOUD_PLAN_BASELINE
cloud-plan-check:
	@set -- --manifest "$$CLOUD_PLAN_MANIFEST"; \
	if [ -n "$$CLOUD_PLAN_BASELINE" ]; then set -- "$$@" --baseline "$$CLOUD_PLAN_BASELINE"; fi; \
	bash infrastructure/gcp/deploy.sh plan "$$@"

.PHONY: local-store-doctor local-store-up local-store-bootstrap local-store-smoke local-store-down
LOCAL_STORE_SOCKET ?= /var/run/docker.sock
LOCAL_STORE_IMAGE_ARGS ?=
export LOCAL_STORE_SESSION LOCAL_STORE_SOCKET LOCAL_STORE_IMAGE_ARGS
local-store-doctor local-store-up local-store-bootstrap local-store-smoke local-store-down:
	$(PLATFORM_PYTHON) -I backend/scripts/local_storage_smoke.py $(@:local-store-%=%) --session "$$LOCAL_STORE_SESSION" --socket "$$LOCAL_STORE_SOCKET" $(LOCAL_STORE_IMAGE_ARGS)

.PHONY: operations-check
operations-check: cloud-plan-check
	bash -n infrastructure/gcp/deploy.sh
	env -i PATH="$$PATH" TMPDIR="$${TMPDIR:-/tmp}" LITELLM_LOCAL_MODEL_COST_MAP=True \
	  $(PLATFORM_PYTHON) -E -s backend/scripts/signed_http_checks.py -q backend/tests/test_local_operations.py backend/tests/test_deployment_script.py backend/tests/test_inference_execution.py backend/tests/test_litellm_gateway.py backend/tests/test_privacy_usage_controls.py backend/tests/test_provider_usage.py backend/tests/test_retrieval_query_planning.py

.PHONY: release-evidence-check
export RELEASE_EVIDENCE_EXPECTED_COMMIT
release-evidence-check:
	@test -n "$$RELEASE_EVIDENCE_EXPECTED_COMMIT" || { echo "Set RELEASE_EVIDENCE_EXPECTED_COMMIT to the full independently reviewed commit SHA" >&2; exit 2; }
	$(PLATFORM_PYTHON) -I backend/scripts/release_evidence_check.py --expected-commit "$$RELEASE_EVIDENCE_EXPECTED_COMMIT"
	$(PLATFORM_PYTHON) -I -m unittest discover -s backend/scripts -p test_release_evidence_check.py

.PHONY: sdk-build sdk-check
sdk-build:
	cd sdk/python && $(UV) build --no-build-isolation --python ../../backend/.venv/bin/python
	cd examples/project-checklist/client && $(UV) build --no-build-isolation --python ../../../backend/.venv/bin/python
	cd examples/project-checklist/host && $(UV) build --no-build-isolation --python ../../../backend/.venv/bin/python

sdk-check:
	$(PLATFORM_PYTHON) backend/scripts/consumer_contract_check.py --check
	PYTHONPATH=sdk/python/src:examples/project-checklist/client/src:examples/project-checklist/host/src \
	  $(PLATFORM_PYTHON) backend/scripts/offline_test_runner.py -q -m 'not loopback_http' \
	    sdk/python/tests backend/tests/test_external_consumer_http.py backend/tests/test_openapi.py \
	    backend/tests/test_planning_experiment.py backend/tests/test_offline_information_handling.py backend/tests/test_source_contracts.py \
	    backend/tests/test_standalone_client.py backend/tests/test_retrieval_context.py \
	    backend/tests/test_retrieval_integrations.py backend/tests/test_application_lifecycle.py \
	    backend/tests/test_inference_execution.py backend/tests/test_provider_usage.py \
	    backend/tests/test_memory_control_api.py backend/tests/test_memory_control_context.py \
	    backend/tests/test_memory_knowledge.py

.PHONY: sdk-install-check
sdk-install-check: sdk-build
	$(PLATFORM_PYTHON) backend/scripts/sdk_install_smoke.py "$(UV)"

.PHONY: mcp-adapter-check
MCP_ADAPTER_PYTHON ?= adapters/mcp_source/.venv/bin/python
MCP_ADAPTER_IMPORT_PATH ?= adapters/mcp_source/src:backend/src
mcp-adapter-check:
	env -i PATH="$$PATH" TMPDIR="$${TMPDIR:-/tmp}" LITELLM_LOCAL_MODEL_COST_MAP=True \
	  PYTHONPATH="$(MCP_ADAPTER_IMPORT_PATH)" $(MCP_ADAPTER_PYTHON) -s backend/scripts/offline_test_runner.py \
	    -q adapters/mcp_source/tests

.PHONY: mcp-context-check
MCP_CONTEXT_IMPORT_PATH ?= adapters/mcp_context/src:backend/src
mcp-context-check:
	env -i PATH="$$PATH" TMPDIR="$${TMPDIR:-/tmp}" LITELLM_LOCAL_MODEL_COST_MAP=True \
	  PYTHONPATH="$(MCP_CONTEXT_IMPORT_PATH):backend/tests" $(MCP_ADAPTER_PYTHON) -s backend/scripts/offline_test_runner.py \
	    -q adapters/mcp_context/tests

.PHONY: workflow-check workflow-postgres-check
workflow-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_workflow_contract.py backend/tests/test_mutations.py

workflow-postgres-check:
	test -n "$$PERSISTENCE_TEST_POSTGRES_DSN"
	cd backend && python -m pytest -q tests/persistence/test_workflow_postgres.py tests/persistence/test_reasoning_workflow_postgres.py tests/persistence/test_reasoning_grounded_postgres.py tests/persistence/test_reasoning_adaptive_postgres.py

.PHONY: release-profile-check release-preflight release-build-report release-canary-check
release-profile-check:
	$(PLATFORM_PYTHON) -I -m unittest discover -s backend/scripts -p 'test_release_profiles.py'
	$(PLATFORM_PYTHON) -I -m unittest discover -s backend/scripts -p 'test_release_artifacts.py'

release-preflight:
	$(PLATFORM_PYTHON) -E -s backend/scripts/release_preflight.py

release-build-report:
	$(PLATFORM_PYTHON) -E -s backend/scripts/release_artifacts.py build --uv "$$(command -v $(UV))"

release-canary-check:
	$(PLATFORM_PYTHON) -E -s backend/scripts/release_preflight.py --measure-synthetic

.PHONY: memory-episode-candidate-eval memory-episode-candidate-check
memory-episode-candidate-eval:
	cd backend && python -m personal_ai.evaluation.episode_candidates

memory-episode-candidate-check:
	cd backend && python -m pytest -q tests/test_episode_candidates.py

.PHONY: memory-episode-check memory-episode-postgres-check
memory-episode-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_episode_candidates.py backend/tests/test_episode_service.py

memory-episode-postgres-check:
	test -n "$(PERSISTENCE_TEST_POSTGRES_DSN)"
	cd backend && python -m pytest -q tests/persistence/test_episode_postgres.py

.PHONY: memory-consolidation-check memory-consolidation-eval
memory-consolidation-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_offline_consolidation.py backend/tests/test_consolidation_adversarial.py

memory-consolidation-eval:
	cd backend && python -m personal_ai.evaluation.consolidation
	cd backend && python -m personal_ai.evaluation.consolidation_quality

.PHONY: memory-consolidation-postgres-check
memory-consolidation-postgres-check:
	test -n "$$PERSISTENCE_TEST_POSTGRES_DSN"
	cd backend && python -m pytest -q tests/persistence/test_consolidation_postgres.py

.PHONY: memory-navigation-check memory-navigation-eval memory-navigation-postgres-check
memory-navigation-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_memory_navigation.py backend/tests/test_memory_navigation_evaluation.py

memory-navigation-eval:
	cd backend && python -m personal_ai.evaluation.memory_navigation

memory-navigation-postgres-check:
	cd backend && python -c 'import os, sys; sys.exit(0 if os.environ.get("PERSISTENCE_TEST_POSTGRES_DSN") else "BLOCKED: configure a disposable PERSISTENCE_TEST_POSTGRES_DSN")'
	cd backend && python -m pytest -q tests/persistence/test_local_persistence.py -k pgvector
	cd backend && python -m pytest -q tests/persistence/test_verified_knowledge_postgres.py

.PHONY: memory-research-check memory-research-eval memory-research-replay
memory-research-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_memory_research_contracts.py backend/tests/test_memory_research_study.py backend/tests/test_memory_research_governance.py

memory-research-eval:
	cd backend && python -m personal_ai.evaluation.memory_longitudinal

memory-research-replay:
	test -n "$(MEMORY_RESEARCH_PACKAGE)"
	cd backend && python -m personal_ai.evaluation.memory_longitudinal --verify "$(MEMORY_RESEARCH_PACKAGE)"

.PHONY: memory-governance-check memory-governance-eval
memory-governance-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_memory_governance.py

memory-governance-eval:
	cd backend && python -m personal_ai.evaluation.memory_governance $(GOVERNANCE_FLAGS)

.PHONY: reasoning-check reasoning-eval
reasoning-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_reasoning_baseline.py backend/tests/test_reasoning_v2.py backend/tests/test_continuation_effort.py

reasoning-eval:
	PYTHONPATH=$(CURDIR)/backend/src $(PLATFORM_PYTHON) -B backend/src/personal_ai/evaluation/reasoning_v2/runner.py

.PHONY: reasoning-orchestrator-check reasoning-orchestrator-eval
reasoning-orchestrator-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_reasoning_orchestrator.py

reasoning-orchestrator-eval:
	PYTHONPATH=$(CURDIR)/backend/src $(PLATFORM_PYTHON) -B -m personal_ai.evaluation.reasoning_orchestrator.runner

.PHONY: reasoning-grounded-check reasoning-grounded-eval
reasoning-grounded-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_reasoning_grounded.py

reasoning-grounded-eval:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -qs backend/tests/test_reasoning_grounded.py -k sealed_evaluation

.PHONY: reasoning-adaptive-check reasoning-adaptive-eval reasoning-adaptive-conformance reasoning-adaptive-rollback
reasoning-adaptive-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_reasoning_adaptive.py

reasoning-adaptive-eval:
	$(PLATFORM_PYTHON) -B backend/scripts/replay_adaptive_history.py

reasoning-adaptive-conformance:
	$(PLATFORM_PYTHON) -B backend/scripts/replay_adaptive_history.py --conformance

reasoning-adaptive-rollback:
	PYTHONPATH=$(CURDIR)/backend/src $(PLATFORM_PYTHON) -B -m personal_ai.reasoning.adaptive_control "$${REASONING_ADAPTIVE_CONTROL_DIR:-}"

.PHONY: reasoning-strategy-comparison-check reasoning-strategy-comparison-eval reasoning-strategy-comparison-validate
reasoning-strategy-comparison-check:
	$(PLATFORM_PYTHON) -m ruff check experiments/reasoning/strategy_comparison
	PYTHONPATH=$(CURDIR) $(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q experiments/reasoning/strategy_comparison/test_comparison.py

reasoning-strategy-comparison-eval:
	@test -n "$(REASONING_COMPARISON_OUTPUT)"
	LITELLM_LOCAL_MODEL_COST_MAP=True $(PLATFORM_PYTHON) -B -m experiments.reasoning.strategy_comparison --output "$(REASONING_COMPARISON_OUTPUT)"

reasoning-strategy-comparison-validate:
	@test -n "$(REASONING_COMPARISON_INPUT)"
	PYTHONPATH=$(CURDIR) $(PLATFORM_PYTHON) -B -m experiments.reasoning.strategy_comparison --validate-receipt "$(REASONING_COMPARISON_INPUT)"

.PHONY: synthetic-reasoning-check synthetic-reasoning-install-check
synthetic-reasoning-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/tests/test_synthetic_reasoning_http.py

synthetic-reasoning-install-check:
	$(PLATFORM_PYTHON) -B backend/scripts/synthetic_reasoning_install.py "$(UV)"

.PHONY: hermetic-fence-check hermetic-capability-check
hermetic-fence-check:
	$(PLATFORM_PYTHON) -B backend/scripts/offline_test_runner.py -q backend/scripts/test_offline_test_runner.py

hermetic-capability-check: hermetic-fence-check reasoning-check reasoning-orchestrator-check reasoning-grounded-check \
	reasoning-adaptive-check reasoning-adaptive-conformance reasoning-strategy-comparison-check synthetic-reasoning-check \
	memory-episode-check memory-consolidation-check memory-navigation-check memory-research-check \
	memory-governance-check workflow-check memory-context-utility-check

.PHONY: context-map context-check inventory
context-map:
	python3 stabilization/scripts/context_map.py list

context-check:
	python3 -m unittest discover -s stabilization/scripts -p 'test_context_map.py'

inventory:
	python3 stabilization/scripts/inventory.py --pas
