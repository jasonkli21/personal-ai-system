"""Typed application configuration loaded from the environment."""

import math
import os
from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, AnyHttpUrl, Field, SecretStr, ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from personal_ai.contracts.delegated_tasks import DelegatedOriginTrust

SensitivityCeiling = Literal["public", "personal", "sensitive", "restricted"]


class ContextBudgetInvalidError(Exception):
    """Invalid operator configuration, without exposing environment values."""


class Settings(BaseSettings):
    """Configuration shared by API, worker, and provider boundaries.

    Values deliberately come only from the environment (or a local untracked
    ``.env`` file). Provider credentials are represented as ``SecretStr`` so
    routine logging and repr output cannot disclose them.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
        populate_by_name=True,
    )

    application_contributions: tuple[str, ...] = ()

    @model_validator(mode="after")
    def validate_contribution_selection(self):
        from personal_ai.applications.selection import validate_selection

        validate_selection(self.application_contributions)
        return self

    task_delegation_enabled: bool = False
    task_delegation_audience: str = Field(default="", max_length=500)
    task_delegation_issuer: str = Field(default="", max_length=200)
    task_delegation_key_id: str = Field(default="", max_length=100)
    task_delegation_private_key: SecretStr = Field(default=SecretStr(""))
    task_origin_trusts: dict[str, DelegatedOriginTrust] = Field(default_factory=dict, max_length=4)
    task_callback_accounts: dict[str, str] = Field(default_factory=dict, max_length=4)
    task_callback_audiences: dict[str, str] = Field(default_factory=dict, max_length=4)
    task_domain_service_account: str = Field(default="", max_length=200)
    task_source_endpoints: dict[str, str] = Field(default_factory=dict, max_length=3)
    task_shopping_enabled: bool = False
    task_shopping_base_url: str = Field(default="", max_length=500)
    task_shopping_audience: str = Field(default="", max_length=500)
    task_shopping_operation_fingerprint: str = Field(default="", max_length=64)
    task_shopping_note_operation_fingerprint: str = Field(default="", max_length=64)
    task_shopping_retained_operation_fingerprints: dict[str, tuple[str, ...]] = Field(
        default_factory=dict, max_length=2
    )

    # Artifact storage remains opt-in; cloud preflight is separate from offline tests.
    artifacts_enabled: bool = False
    artifact_store: Literal["memory", "gcs"] = "memory"
    artifact_gcs_bucket: str = Field(default="", max_length=63)
    artifact_gcs_region: str = "us-central1"
    artifact_gcs_preflight_verified: bool = False
    artifact_gcs_preflight_reference: str = Field(default="", max_length=500)
    artifact_max_operations_per_day: int = Field(default=1000, ge=1, le=1000)
    artifact_max_write_bytes_per_day: int = Field(default=16777216, ge=1, le=16777216)
    artifact_max_live_bytes: int = Field(default=67108864, ge=1, le=67108864)
    artifact_max_objects: int = Field(default=10000, ge=1, le=10000)

    ai_provider: str = Field(min_length=1)
    ai_model: str = Field(min_length=1)
    # Operator-only, closed catalog. No HTTP/provider-name override is accepted.
    inference_profile: Literal[
        "offline_fake", "offline_fake_alt", "legacy_gemini", "local_llama", "groq", "cloudflare_workers_ai"
    ] = "offline_fake"
    inference_cost_mode: Literal[
        "offline_fake", "strict_free", "local_only", "mostly_free_opt_in", "explicit_paid"
    ] = "offline_fake"
    reasoning_enabled: bool = False
    reasoning_effort_ceiling: Literal["low", "medium", "high", "max"] = "low"
    inference_summary_profile: Literal[
        "disabled", "offline_fake", "offline_fake_alt", "legacy_gemini"
    ] = "disabled"
    inference_extraction_profile: Literal["disabled", "legacy_gemini"] = "disabled"
    inference_embedding_profile: Literal["disabled", "legacy_gemini"] = "disabled"
    local_llama_socket: str = Field(default="", max_length=100)
    local_llama_model_sha256: str = Field(default="", pattern=r"^(?:[a-f0-9]{64})?$")
    local_llama_build: str = Field(default="", pattern=r"^(?:b[0-9]+-[a-f0-9]{7,40})?$")
    local_llama_approval: str = Field(default="", pattern=r"^[A-Za-z0-9._:/-]{0,160}$")
    ai_api_key: SecretStr = Field(default=SecretStr(""))
    routing_shadow_enabled: bool = False
    routing_shadow_artifact: dict[str, object] = Field(default_factory=dict, max_length=16)
    # usage accounting endpoint facts are account-specific operator attestations. They
    # remain disabled/unknown by default and never contain credential values.
    gemini_account_scope_id: str = Field(default="", max_length=200)
    gemini_credential_scope_id: str = Field(default="gemini-primary-key", max_length=200)
    gemini_endpoint_context_limit_tokens: int | None = Field(default=None, ge=1, le=2_000_000)
    gemini_endpoint_output_limit_tokens: int | None = Field(default=None, ge=1, le=1_000_000)
    gemini_embedding_context_limit_tokens: int | None = Field(default=None, ge=1, le=2_000_000)
    gemini_free_tier_verified: bool = False
    gemini_privacy_approved: bool = False
    gemini_privacy_max_sensitivity: SensitivityCeiling = "public"
    gemini_preflight_reference: str = Field(default="", max_length=500)
    gemini_counter_compatibility_verified: bool = False
    gemini_counter_preflight_reference: str = Field(default="", max_length=500)
    gemini_structured_output_verified: bool = False
    gemini_structured_schema_ids: tuple[str, ...] = Field(default=(), max_length=128)
    gemini_quota_membership_verified: bool = False
    gemini_quota_buckets: tuple[dict[str, object], ...] = Field(default=(), max_length=32)
    # provider adapters reference adapters stay inactive until an operator records
    # account/model-specific cost, privacy, and compatibility preflight evidence.
    groq_adapter_enabled: bool = False
    groq_model: str = Field(default="", max_length=200)
    groq_api_key: SecretStr = Field(default=SecretStr(""))
    groq_free_tier_verified: bool = False
    groq_privacy_approved: bool = False
    groq_privacy_max_sensitivity: SensitivityCeiling = "public"
    groq_account_scope_id: str = Field(default="", max_length=200)
    groq_credential_scope_id: str = Field(default="groq-primary-key", max_length=200)
    groq_endpoint_context_limit_tokens: int | None = Field(default=None, ge=1, le=2_000_000)
    groq_endpoint_output_limit_tokens: int | None = Field(default=None, ge=1, le=1_000_000)
    groq_quota_membership_verified: bool = False
    groq_quota_buckets: tuple[dict[str, object], ...] = Field(default=(), max_length=32)
    groq_approved_model_aliases: tuple[str, ...] = Field(default=(), max_length=8)
    groq_structured_schema_ids: tuple[str, ...] = Field(default=(), max_length=128)
    groq_structured_output_verified: bool = False
    groq_preflight_reference: str = Field(default="", max_length=500)
    cloudflare_adapter_enabled: bool = False
    cloudflare_account_id: str = Field(default="", max_length=64)
    cloudflare_model: str = Field(default="", max_length=200)
    cloudflare_api_token: SecretStr = Field(default=SecretStr(""))
    cloudflare_free_tier_verified: bool = False
    cloudflare_privacy_approved: bool = False
    cloudflare_privacy_max_sensitivity: SensitivityCeiling = "public"
    cloudflare_credential_scope_id: str = Field(default="cloudflare-primary-token", max_length=200)
    cloudflare_endpoint_context_limit_tokens: int | None = Field(default=None, ge=1, le=2_000_000)
    cloudflare_endpoint_output_limit_tokens: int | None = Field(default=None, ge=1, le=1_000_000)
    cloudflare_quota_membership_verified: bool = False
    cloudflare_quota_buckets: tuple[dict[str, object], ...] = Field(default=(), max_length=32)
    cloudflare_approved_model_aliases: tuple[str, ...] = Field(default=(), max_length=8)
    cloudflare_structured_schema_ids: tuple[str, ...] = Field(default=(), max_length=128)
    cloudflare_structured_output_verified: bool = False
    cloudflare_preflight_reference: str = Field(default="", max_length=500)
    # Additional neutral endpoint profiles are fully typed, bounded JSON facts.
    # EndpointProfile forbids unknown fields, including credential values.
    inference_additional_endpoint_profiles: tuple[dict[str, object], ...] = Field(
        default=(), max_length=32
    )
    external_dispatch_grant_issuer: str = Field(
        default="personal-ai-api", min_length=1, max_length=200
    )
    external_dispatch_grant_key_id: str = Field(default="", max_length=100)
    # Raw Ed25519 private key as unpadded base64url. Store in Secret Manager or
    # an untracked local environment file; never expose it to browser or bridge.
    external_dispatch_grant_private_key: SecretStr = Field(default=SecretStr(""))
    # External turn acceptance stays unavailable until membership, source
    # revocation, and storage acceptance gates are explicitly reviewed.
    external_turn_acceptance_enabled: bool = False
    gcp_project_id: str = Field(default="", max_length=200)
    persistence_local_postgres_dsn: SecretStr = Field(
        default=SecretStr(
            "postgresql://personal_ai:personal_ai_local_only@127.0.0.1:54329/personal_ai"
        )
    )
    persistence_local_dynamodb_endpoint: str = Field(
        default="http://127.0.0.1:8000", min_length=1, max_length=300
    )
    app_environment: str = Field(default="local", pattern=r"^(local|test|staging|production)$")
    # Deployed runtime persistence uses the verified Neon pooler and federated AWS role.
    deployed_persistence_enabled: bool = Field(
        default=False,
        validation_alias=AliasChoices(
            "DEPLOYED_PERSISTENCE_ENABLED", "P10_CLOUD_ADAPTERS_CONFIGURED"
        ),
    )
    deployed_neon_runtime_dsn: SecretStr = Field(
        default=SecretStr(""),
        validation_alias=AliasChoices(
            "DEPLOYED_NEON_RUNTIME_DSN", "P10_NEON_RUNTIME_DSN"
        ),
    )
    deployed_neon_pool_max_size: int = Field(
        default=4,
        ge=1,
        le=4,
        validation_alias=AliasChoices(
            "DEPLOYED_NEON_POOL_MAX_SIZE", "P10_NEON_POOL_MAX_SIZE"
        ),
    )
    deployed_dynamodb_region: str = Field(
        default="us-east-1",
        min_length=1,
        max_length=32,
        validation_alias=AliasChoices(
            "DEPLOYED_DYNAMODB_REGION", "P10_DYNAMODB_REGION"
        ),
    )
    deployed_dynamodb_table_name: str = Field(
        default="personal-ai-runtime-v1",
        min_length=3,
        max_length=255,
        validation_alias=AliasChoices(
            "DEPLOYED_DYNAMODB_TABLE_NAME", "P10_DYNAMODB_TABLE_NAME"
        ),
    )
    deployed_dynamodb_role_arn: str = Field(
        default="",
        max_length=600,
        validation_alias=AliasChoices(
            "DEPLOYED_DYNAMODB_ROLE_ARN", "P10_DYNAMODB_ROLE_ARN"
        ),
    )
    deployed_dynamodb_identity_token_audience: str = Field(
        default="",
        max_length=500,
        validation_alias=AliasChoices(
            "DEPLOYED_DYNAMODB_IDENTITY_TOKEN_AUDIENCE",
            "P10_DYNAMODB_IDENTITY_TOKEN_AUDIENCE",
        ),
    )
    auth_mode: str = Field(default="development", pattern=r"^(development|google_oidc)$")
    auth_required: bool = False
    auth_issuer: str = Field(default="https://accounts.google.com", min_length=1, max_length=200)
    auth_audience: str = Field(default="", max_length=500)
    auth_allowed_emails: tuple[str, ...] = Field(default=(), max_length=1)
    auth_hosted_domain: str = Field(default="", max_length=253)
    # Absolute operator-owned JSON policy; empty means no external clients.
    auth_application_clients_file: str = Field(default="", max_length=1000)
    auth_recent_token_seconds: int = Field(default=300, ge=60, le=900)
    # HMAC key keeps destination choice handles opaque and binds them to one
    # grant issuance, owner/actor and exact destination. Required with federation.
    federation_choice_hmac_key: SecretStr = Field(default=SecretStr(""))
    # Travel context reads are a separate opt-in integration. In hosted mode
    # both the Travel service audience/account and verified user identity are
    # required; local/test mode may use the explicit local owner fixture.
    travel_context_enabled: bool = False
    travel_federation_enabled: bool = False
    travel_context_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:8000")
    travel_context_service_audience: str = Field(default="", max_length=500)
    travel_context_service_account: str = Field(default="", max_length=254)
    travel_context_timeout_seconds: float = Field(default=3.0, gt=0, le=10)
    # Shopping has a separately authenticated, versioned read-only source.
    # It is off until the service/user identity mapping is configured and accepted.
    shopping_context_enabled: bool = False
    shopping_context_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:8000")
    shopping_context_service_audience: str = Field(default="", max_length=500)
    shopping_context_service_account: str = Field(default="", max_length=254)
    shopping_context_timeout_seconds: float = Field(default=3.0, gt=0, le=10)
    # Finance context is a separate, high-sensitivity read contract. Both its
    # Finance-side gate and the exact Google service/user identities are required.
    finance_context_enabled: bool = False
    finance_context_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:8000")
    finance_context_service_audience: str = Field(default="", max_length=500)
    finance_context_service_account: str = Field(default="", max_length=254)
    finance_context_timeout_seconds: float = Field(default=3.0, gt=0, le=10)
    # Health context is separately gated; the source app also requires an exact
    # service identity and a recent Firebase user token before it will read data.
    health_context_enabled: bool = False
    health_context_base_url: AnyHttpUrl = AnyHttpUrl("http://localhost:8000")
    health_context_service_audience: str = Field(default="", max_length=500)
    health_context_service_account: str = Field(default="", max_length=254)
    health_context_timeout_seconds: float = Field(default=3.0, gt=0, le=10)
    # Health federation is separately gated and signs a short-lived request-bound
    # assertion; no user bearer credential is forwarded to the Health service.
    health_federation_enabled: bool = False
    health_federation_delegation_issuer: str = Field(
        default="personal-ai-system", min_length=2, max_length=100
    )
    health_federation_delegation_key_id: str = Field(
        default="health-federation-v1", min_length=1, max_length=80
    )
    health_federation_delegation_private_key: SecretStr = Field(default=SecretStr(""))
    worker_push_auth_required: bool = False
    worker_push_audience: str = Field(default="", max_length=500)
    worker_push_service_account: str = Field(default="", max_length=254)
    worker_maintenance_auth_required: bool = False
    worker_maintenance_audience: str = Field(default="", max_length=500)
    worker_maintenance_service_account: str = Field(default="", max_length=254)
    observability_redaction_version: str = Field(
        default="redaction-v1", min_length=1, max_length=100
    )
    api_rate_limit_per_minute: int = Field(default=60, ge=1, le=10000)
    provider_calls_per_day_limit: int = Field(default=100, ge=1, le=100000)
    input_tokens_per_day_limit: int = Field(default=200000, ge=1, le=100000000)
    provider_usage_retention_days: int = Field(default=90, ge=7, le=365)
    provider_usage_max_attempts_per_request: int = Field(default=64, ge=1, le=256)
    provider_usage_max_tokens_per_request: int = Field(default=200000, ge=1, le=2000000)
    provider_usage_default_cooldown_seconds: int = Field(default=60, ge=1, le=3600)
    provider_usage_header_freshness_seconds: int = Field(default=60, ge=1, le=3600)
    provider_usage_stale_attempt_seconds: int = Field(default=360, ge=30, le=3600)
    provider_usage_inspection_enabled: bool = False
    chat_kill_switch_enabled: bool = False
    research_kill_switch_enabled: bool = False
    worker_kill_switch_enabled: bool = False
    external_providers_kill_switch_enabled: bool = False
    maintenance_enabled: bool = False
    maintenance_batch_size: int = Field(default=40, ge=1, le=100)
    export_enabled: bool = False
    deletion_enabled: bool = False
    deletion_grace_period_days: int = Field(default=7, ge=1, le=90)
    export_max_records: int = Field(default=5000, ge=1, le=50000)
    export_max_bytes: int = Field(default=8_388_608, ge=65536, le=33_554_432)
    request_timeout_seconds: float = Field(default=30, gt=0, le=300)
    max_context_tokens: int = Field(default=32_768, gt=0)
    max_response_tokens: int = Field(default=4_096, gt=0)
    context_safety_margin_tokens: int = Field(default=1_024, ge=0)
    context_profile_max_tokens: int = Field(default=512, ge=1, le=32_768)
    context_domain_max_tokens: int = Field(default=2_048, ge=1, le=32_768)
    context_tool_max_tokens: int = Field(default=1_024, ge=1, le=32_768)
    context_client_max_tokens: int = Field(default=512, ge=1, le=32_768)
    summary_trigger_tokens: int = Field(default=12_000, gt=0)
    max_summary_tokens: int = Field(default=2_048, gt=0)
    context_inspection_enabled: bool = False
    # Explicit owner consent is separate from destination/provider policy.
    profile_sharing_enabled: bool = False

    memory_enabled: bool = False
    memory_extraction_enabled: bool = False
    memory_inspection_enabled: bool = False
    memory_knowledge_admission_enabled: bool = False
    memory_knowledge_selection_enabled: bool = False
    memory_agent_tools_enabled: bool = False
    memory_user_management_enabled: bool = False
    memory_portability_enabled: bool = False
    memory_user_mutations_enabled: bool = False
    memory_embedding_model: str = Field(default="gemini-embedding-001", min_length=1)
    memory_embedding_dimensions: int = Field(default=768, gt=0, le=2048)
    memory_embedding_batch_size: int = Field(default=8, gt=0, le=100)
    memory_max_candidates_per_turn: int = Field(default=4, gt=0, le=16)
    memory_retrieval_candidate_limit: int = Field(default=20, gt=0, le=100)
    memory_retrieval_limit: int = Field(default=4, gt=0)
    memory_min_similarity: float = Field(default=0.8, ge=0, le=1)
    memory_max_context_tokens: int = Field(default=512, gt=0)
    memory_timeout_seconds: float = Field(default=5, gt=0, le=30)
    memory_sensitive_terms: tuple[str, ...] = ()
    memory_experiment_variant: str = Field(
        default="fixed", pattern=r"^(fixed|scored|consolidated|compact)$"
    )
    memory_scoring_policy_version: str = Field(default="score-v1", min_length=1, max_length=100)
    memory_score_similarity_weight: float = Field(default=0.50, ge=0, le=1)
    memory_score_importance_weight: float = Field(default=0.15, ge=0, le=1)
    memory_score_recency_weight: float = Field(default=0.15, ge=0, le=1)
    memory_score_frequency_weight: float = Field(default=0.10, ge=0, le=1)
    memory_score_confidence_weight: float = Field(default=0.10, ge=0, le=1)
    memory_recency_half_life_days: float = Field(default=90, gt=0, le=36500)
    memory_consolidation_enabled: bool = False
    memory_consolidation_max_sources: int = Field(default=4, ge=2, le=4)
    memory_contradiction_automation_enabled: bool = False
    memory_forgetting_enabled: bool = False
    memory_lifecycle_worker_enabled: bool = False
    memory_lifecycle_inspection_enabled: bool = False
    memory_lifecycle_topic: str = Field(default="personal-ai-async", min_length=1, max_length=200)
    memory_job_max_attempts: int = Field(default=3, ge=1, le=10)
    memory_job_execution_seconds: int = Field(default=30, ge=1, le=30)
    memory_job_lease_seconds: int = Field(default=60, ge=30, le=300)
    memory_job_candidate_limit: int = Field(default=40, ge=1, le=100)

    research_storage: str = Field(default="postgres", pattern=r"^(postgres|memory)$")
    # retrieval selection is explicit; model-context access is independently default-off.
    retrieval_enabled: bool = False
    retrieval_context_enabled: bool = False
    retrieval_external_enabled: bool = False
    retrieval_installation_file: str = Field(default="", max_length=4096)
    retrieval_attempt_journal_file: str = Field(default="", max_length=4096)
    retrieval_timeout_seconds: float = Field(default=3, gt=0, le=10)
    research_enabled: bool = False
    research_inspection_enabled: bool = False
    research_search_adapter: str = Field(default="fake", pattern=r"^[a-z][a-z0-9_-]{0,99}$")
    research_packing_strategy: str = Field(
        default="literal-extractive-v1", pattern=r"^(literal-extractive-v1|compact-extractive-v1)$"
    )
    research_retrieval_experiments_enabled: bool = False
    research_query_strategy: str = Field(
        default="literal-snippet-v1", pattern=r"^(literal-snippet-v1|qualifier-v1|expansion-v1)$"
    )
    research_planner: str = Field(default="deterministic", pattern=r"^deterministic$")
    research_reranker: str = Field(default="deterministic", pattern=r"^deterministic$")
    research_provider_storage_approved: bool = False
    research_api_key: SecretStr = Field(default=SecretStr(""))
    research_brave_prepaid_verified: bool = False
    research_brave_auto_reload_disabled: bool = False
    research_brave_no_paid_balance_verified: bool = False
    research_brave_source_rights_verified: bool = False
    research_brave_account_scope_id: str = Field(default="", max_length=200)
    research_brave_credential_scope_id: str = Field(default="brave-primary-key", max_length=200)
    research_brave_preflight_reference: str = Field(default="", max_length=500)
    research_brave_rights_epoch: str = Field(default="", max_length=100)
    research_brave_quota_buckets: tuple[dict[str, object], ...] = Field(default=(), max_length=32)
    research_max_queries: int = Field(default=1, ge=1, le=3)
    research_max_sources: int = Field(default=8, ge=1, le=12)
    research_max_response_bytes: int = Field(default=131072, ge=1024, le=262144)
    research_max_redirects: int = Field(default=0, ge=0, le=0)
    research_max_concurrency: int = Field(default=1, ge=1, le=1)
    research_attempt_limit: int = Field(default=2, ge=1, le=3)
    research_evidence_ttl_general_seconds: int = Field(default=86400, ge=60, le=604800)
    research_evidence_ttl_current_seconds: int = Field(default=3600, ge=60, le=86400)
    research_max_evidence_context_tokens: int = Field(default=4096, ge=1)
    research_timeout_seconds: float = Field(default=30, gt=0, le=120)
    research_provider_timeout_seconds: float = Field(default=10, gt=0, le=30)
    research_min_request_interval_seconds: float = Field(default=1, ge=1, le=60)
    iterative_research_enabled: bool = False
    iterative_progress_enabled: bool = False
    iterative_research_policy_version: str = Field(
        default="iterative-research-policy-v1", pattern=r"^iterative-research-policy-v1$"
    )
    iterative_max_iterations: int = Field(default=3, ge=1, le=5)
    iterative_max_queries: int = Field(default=3, ge=1, le=3)
    iterative_max_sources: int = Field(default=12, ge=1, le=12)
    iterative_max_elapsed_seconds: int = Field(default=90, ge=1, le=300)
    iterative_max_tokens: int = Field(default=16_000, ge=512, le=32_768)
    iterative_max_provider_cost_usd: Decimal = Field(
        default=Decimal("0.05"), ge=0, le=Decimal("1.00")
    )
    iterative_allowed_domains: tuple[str, ...] = Field(
        default=("example.org",), min_length=1, max_length=12
    )
    iterative_synthesis_reserve_tokens: int = Field(default=4096, ge=128, le=8192)
    iterative_synthesis_reserve_seconds: int = Field(default=20, ge=1, le=60)
    iterative_search_cost_usd: Decimal = Field(default=Decimal("0.005"), ge=0, le=Decimal("0.10"))
    iterative_synthesis_cost_usd: Decimal = Field(
        default=Decimal("0.005"), ge=0, le=Decimal("0.10")
    )

    travel_enabled: bool = False
    shopping_enabled: bool = False
    domain_inspection_enabled: bool = False
    domain_max_results: int = Field(default=8, ge=1, le=12)
    domain_max_comparison_rows: int = Field(default=12, ge=1, le=24)
    domain_max_response_bytes: int = Field(default=131072, ge=1024, le=262144)
    domain_provider_timeout_seconds: float = Field(default=10, gt=0, le=30)
    travel_places_adapter: str = Field(default="fake", pattern=r"^(fake|osm_nominatim)$")
    travel_provider_policy_approved: bool = False
    travel_osm_contact_email: str = Field(default="", max_length=254)
    travel_osm_user_agent: str = Field(default="PersonalAISystem/0.1", min_length=8, max_length=200)
    travel_min_request_interval_seconds: float = Field(default=1, ge=1, le=60)
    travel_place_ttl_seconds: int = Field(default=604800, ge=300, le=2592000)
    shopping_products_adapter: str = Field(default="fake", pattern=r"^(fake|open_food_facts)$")
    shopping_provider_policy_approved: bool = False
    shopping_off_user_agent: str = Field(default="", max_length=200)
    shopping_off_base_url: AnyHttpUrl = Field(default="https://world.openfoodfacts.net")
    shopping_min_request_interval_seconds: float = Field(default=4, ge=4, le=60)
    shopping_product_ttl_seconds: int = Field(default=2592000, ge=3600, le=7776000)

    decision_enabled: bool = False
    decision_inspection_enabled: bool = False
    entity_resolution_policy_version: str = Field(
        default="resolve-v2", min_length=1, max_length=100
    )
    entity_match_threshold: float = Field(default=0.9, ge=0, le=1)
    decision_constraint_policy_version: str = Field(
        default="constraint-v1", min_length=1, max_length=100
    )
    decision_ranking_policy_version: str = Field(default="rank-v1", min_length=1, max_length=100)
    decision_feature_preference_weight: float = Field(default=1.0, ge=0, le=1)
    decision_max_candidates: int = Field(default=12, ge=1, le=24)
    decision_max_comparison_rows: int = Field(default=12, ge=1, le=24)

    itinerary_proposals_enabled: bool = False
    itinerary_proposal_generator: str = Field(default="fake", pattern=r"^(fake|gemini)$")
    itinerary_proposal_provider_enabled: bool = False
    itinerary_proposal_storage: str = Field(default="postgres", pattern=r"^(postgres|memory)$")
    itinerary_proposal_timeout_seconds: float = Field(default=35, gt=0, le=45)
    itinerary_proposal_max_input_tokens: int = Field(default=4096, ge=512, le=32768)
    itinerary_proposal_max_output_tokens: int = Field(default=2048, ge=128, le=4096)
    itinerary_proposal_max_response_bytes: int = Field(default=32768, ge=1024, le=131072)

    booking_extractions_enabled: bool = False
    booking_extraction_generator: str = Field(default="fake", pattern=r"^(fake|gemini)$")
    booking_extraction_provider_enabled: bool = False
    booking_extraction_storage: str = Field(default="postgres", pattern=r"^(postgres|memory)$")
    booking_extraction_timeout_seconds: float = Field(default=30, gt=0, le=35)
    booking_extraction_max_input_tokens: int = Field(default=8192, ge=512, le=32768)
    booking_extraction_max_output_tokens: int = Field(default=2048, ge=128, le=4096)

    @model_validator(mode="after")
    def validate_context_budget(self) -> "Settings":
        self._validate_task_configuration()
        self._validate_application_source_configuration()
        self._validate_artifact_configuration()
        self._validate_provider_configuration()
        return self._validate_runtime_configuration()

    def _validate_task_configuration(self) -> None:
        if (
            self.task_shopping_enabled
            or self.task_source_endpoints
            or self.task_shopping_retained_operation_fingerprints
        ):
            import re
            from urllib.parse import urlsplit

            if not self.task_delegation_enabled or not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.iam\.gserviceaccount\.com", self.task_domain_service_account
            ):
                raise ValueError("task_domain_identity_configuration_required")
            for (
                operation,
                fingerprints,
            ) in self.task_shopping_retained_operation_fingerprints.items():
                if (
                    operation not in {"project.set_budget", "project.append_context_note"}
                    or not 1 <= len(fingerprints) <= 8
                    or len(set(fingerprints)) != len(fingerprints)
                    or any(not re.fullmatch(r"[0-9a-f]{64}", value) for value in fingerprints)
                ):
                    raise ValueError("task_retained_operation_configuration_invalid")
            for app, endpoint in self.task_source_endpoints.items():
                parsed = urlsplit(endpoint)
                if (
                    app not in {"finance", "travel", "health"}
                    or parsed.scheme != "https"
                    or not parsed.hostname
                    or parsed.username
                    or parsed.password
                    or parsed.query
                    or parsed.fragment
                    or parsed.path not in {"", "/"}
                ):
                    raise ValueError("task_source_endpoint_invalid")
        if self.task_shopping_enabled:
            import re
            from urllib.parse import urlsplit

            parsed = urlsplit(self.task_shopping_base_url)
            if (
                parsed.scheme != "https"
                or not parsed.hostname
                or parsed.username
                or parsed.password
                or parsed.query
                or parsed.fragment
                or parsed.path not in {"", "/"}
                or not self.task_shopping_audience.startswith("https://")
                or not re.fullmatch(r"[0-9a-f]{64}", self.task_shopping_operation_fingerprint)
                or (
                    self.task_shopping_note_operation_fingerprint
                    and not re.fullmatch(
                        r"[0-9a-f]{64}", self.task_shopping_note_operation_fingerprint
                    )
                )
                or "shopping" not in self.task_callback_accounts
            ):
                raise ValueError("task_shopping_configuration_required")
        if self.task_delegation_enabled:
            import base64
            import re

            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

            if (
                self.auth_mode != "google_oidc"
                or not self.auth_required
                or not self.task_delegation_audience.startswith("https://")
                or not self.task_delegation_issuer
                or not self.task_delegation_key_id
            ):
                raise ValueError("task_delegation_identity_configuration_required")
            try:
                private = self.task_delegation_private_key.get_secret_value()
                Ed25519PrivateKey.from_private_bytes(
                    base64.b64decode(
                        private + "=" * (-len(private) % 4), altchars=b"-_", validate=True
                    )
                )
            except (ValueError, TypeError) as error:
                raise ValueError("task_delegation_key_invalid") from error
            if any(
                app not in {"finance", "travel", "health", "shopping"}
                for app in self.task_origin_trusts
            ):
                raise ValueError("task_delegation_source_invalid")
            if any(
                app not in {"shopping", "finance", "travel", "health"}
                or not re.fullmatch(r"[^@\s]+@[^@\s]+\.iam\.gserviceaccount\.com", account)
                for app, account in self.task_callback_accounts.items()
            ):
                raise ValueError("task_callback_identity_invalid")
            if any(
                app not in self.task_callback_accounts or not audience.startswith("https://")
                for app, audience in self.task_callback_audiences.items()
            ):
                raise ValueError("task_callback_audience_invalid")
            if (
                self.task_shopping_enabled
                and "shopping" in self.task_callback_audiences
                and self.task_callback_audiences["shopping"] != self.task_shopping_audience
            ):
                raise ValueError("task_callback_audience_mismatch")

    def _validate_application_source_configuration(self) -> None:
        if (
            self.travel_federation_enabled
            or self.health_federation_enabled
            or self.finance_context_enabled
        ) and len(self.federation_choice_hmac_key.get_secret_value().encode("utf-8")) < 32:
            raise ValueError("federation_choice_hmac_key_required")
        if self.travel_context_enabled or self.travel_federation_enabled:
            travel_url = str(self.travel_context_base_url)
            if self.auth_mode == "google_oidc":
                if (
                    not self.auth_required
                    or not travel_url.startswith("https://")
                    or not self.travel_context_service_audience.startswith("https://")
                    or not self.travel_context_service_account.strip()
                ):
                    raise ValueError("travel_context_identity_configuration_required")
            elif self.app_environment not in {"local", "test"}:
                raise ValueError("travel_context_development_identity_local_only")
        if self.shopping_context_enabled:
            shopping_url = str(self.shopping_context_base_url)
            if (
                self.auth_mode != "google_oidc"
                or not self.auth_required
                or not shopping_url.startswith("https://")
                or not self.shopping_context_service_audience.startswith("https://")
                or not self.shopping_context_service_account.strip()
            ):
                raise ValueError("shopping_context_identity_configuration_required")
        if self.finance_context_enabled:
            finance_url = str(self.finance_context_base_url)
            if (
                self.auth_mode != "google_oidc"
                or not self.auth_required
                or not finance_url.startswith("https://")
                or not self.finance_context_service_audience.startswith("https://")
                or not self.finance_context_service_account.strip()
            ):
                raise ValueError("finance_context_identity_configuration_required")
        if self.health_context_enabled or self.health_federation_enabled:
            health_url = str(self.health_context_base_url)
            if (
                self.auth_mode != "google_oidc"
                or not self.auth_required
                or not health_url.startswith("https://")
                or not self.health_context_service_audience.startswith("https://")
                or not self.health_context_service_account.strip()
            ):
                raise ValueError("health_context_identity_configuration_required")
        if self.health_federation_enabled:
            if (
                not self.health_federation_delegation_issuer.strip()
                or not self.health_federation_delegation_key_id.strip()
            ):
                raise ValueError("health_federation_delegation_configuration_required")
            import base64

            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

            encoded_key = self.health_federation_delegation_private_key.get_secret_value().strip()
            try:
                private_key = base64.b64decode(
                    encoded_key + "=" * (-len(encoded_key) % 4),
                    altchars=b"-_",
                    validate=True,
                )
                Ed25519PrivateKey.from_private_bytes(private_key)
            except (ValueError, TypeError):
                raise ValueError("health_federation_delegation_key_invalid") from None
        signer_key = self.external_dispatch_grant_private_key.get_secret_value().strip()
        signer_configured = bool(
            signer_key
            or self.external_dispatch_grant_key_id
            or self.external_dispatch_grant_issuer != "personal-ai-api"
        )
        if signer_configured:
            if not signer_key or not self.external_dispatch_grant_key_id.strip():
                raise ValueError("external_dispatch_signer_configuration_incomplete")
            import base64

            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

            try:
                raw_key = base64.b64decode(
                    signer_key + "=" * (-len(signer_key) % 4),
                    altchars=b"-_",
                    validate=True,
                )
                Ed25519PrivateKey.from_private_bytes(raw_key)
            except (ValueError, TypeError):
                raise ValueError("external_dispatch_signer_configuration_invalid") from None

    def _validate_artifact_configuration(self) -> None:
        if self.artifacts_enabled:
            if self.artifact_store == "memory" and self.app_environment not in {"local", "test"}:
                raise ValueError("artifact_memory_store_local_only")
            if self.artifact_store == "gcs" and (
                not self.artifact_gcs_preflight_verified
                or not self.artifact_gcs_preflight_reference.strip()
                or not self.artifact_gcs_bucket
                or self.artifact_gcs_region not in {"us-west1", "us-central1", "us-east1"}
            ):
                raise ValueError("artifact_gcs_preflight_required")

    def _validate_provider_configuration(self) -> None:
        # Maintenance must not mistake the longest configured outbound call
        # for a dead worker. The extra minute covers scheduling and settlement.
        minimum_stale_seconds = math.ceil(self.request_timeout_seconds + 60)
        if self.provider_usage_stale_attempt_seconds < minimum_stale_seconds:
            raise ValueError("provider_usage_stale_attempt_timeout_unsafe")
        for aliases in (self.groq_approved_model_aliases, self.cloudflare_approved_model_aliases):
            if len(set(aliases)) != len(aliases) or any(
                not alias or alias != alias.strip() or len(alias) > 200 for alias in aliases
            ):
                raise ValueError("provider_model_aliases_invalid")
        if self.gemini_free_tier_verified and (
            not self.gemini_account_scope_id.strip() or not self.gemini_preflight_reference.strip()
        ):
            raise ValueError("gemini_endpoint_preflight_required")
        if self.gemini_privacy_approved and not self.gemini_preflight_reference.strip():
            raise ValueError("gemini_endpoint_preflight_required")
        if self.gemini_counter_compatibility_verified and (
            not self.gemini_counter_preflight_reference.strip()
            or not self.gemini_account_scope_id.strip()
        ):
            raise ValueError("gemini_counter_preflight_required")
        if self.gemini_structured_output_verified and not self.gemini_structured_schema_ids:
            raise ValueError("gemini_structured_schema_coverage_required")
        if self.gemini_quota_membership_verified and not self.gemini_quota_buckets:
            raise ValueError("gemini_quota_bucket_required")
        if self.groq_quota_membership_verified and not self.groq_quota_buckets:
            raise ValueError("groq_quota_bucket_required")
        if self.cloudflare_quota_membership_verified and not self.cloudflare_quota_buckets:
            raise ValueError("cloudflare_quota_bucket_required")
        if self.groq_free_tier_verified and (
            not self.groq_account_scope_id.strip() or not self.groq_preflight_reference.strip()
        ):
            raise ValueError("groq_endpoint_preflight_required")
        if self.groq_privacy_approved and not self.groq_preflight_reference.strip():
            raise ValueError("groq_endpoint_preflight_required")
        if self.cloudflare_free_tier_verified and (
            not self.cloudflare_account_id.strip()
            or not self.cloudflare_preflight_reference.strip()
        ):
            raise ValueError("cloudflare_endpoint_preflight_required")
        if self.cloudflare_privacy_approved and not self.cloudflare_preflight_reference.strip():
            raise ValueError("cloudflare_endpoint_preflight_required")
        if self.groq_adapter_enabled and (
            not self.groq_model
            or not self.groq_api_key.get_secret_value()
            or not self.groq_free_tier_verified
            or not self.groq_privacy_approved
            or not self.groq_preflight_reference.strip()
        ):
            raise ValueError("groq_provider_preflight_required")
        if self.cloudflare_adapter_enabled and (
            not self.cloudflare_account_id
            or not self.cloudflare_model
            or not self.cloudflare_api_token.get_secret_value()
            or not self.cloudflare_free_tier_verified
            or not self.cloudflare_privacy_approved
            or not self.cloudflare_preflight_reference.strip()
        ):
            raise ValueError("cloudflare_provider_preflight_required")

    def _validate_runtime_configuration(self) -> "Settings":
        if self.deployed_persistence_enabled:
            if self.app_environment not in {"staging", "production"}:
                raise ValueError("deployed_persistence_requires_staging_or_production")
            from personal_ai.persistence.dynamodb.cloud import FederatedDynamoDBConfig
            from personal_ai.persistence.postgres.neon import NeonRuntimeDatabase

            dsn = self.deployed_neon_runtime_dsn.get_secret_value()
            NeonRuntimeDatabase(
                dsn,
                environment=self.app_environment,
                max_size=self.deployed_neon_pool_max_size,
            )
            FederatedDynamoDBConfig(
                region=self.deployed_dynamodb_region,
                table_name=self.deployed_dynamodb_table_name,
                role_arn=self.deployed_dynamodb_role_arn,
                identity_token_audience=self.deployed_dynamodb_identity_token_audience,
            ).validate()
        available = (
            self.max_context_tokens - self.max_response_tokens - self.context_safety_margin_tokens
        )
        if available <= 0 or self.max_summary_tokens >= available:
            raise ValueError("context_budget_invalid")
        if self.summary_trigger_tokens > available:
            raise ValueError("context_budget_invalid")
        for name in (
            "context_profile_max_tokens",
            "context_domain_max_tokens",
            "context_tool_max_tokens",
            "context_client_max_tokens",
        ):
            if name in self.model_fields_set and getattr(self, name) > available:
                raise ValueError("context_budget_invalid")
        if self.memory_retrieval_limit > self.memory_retrieval_candidate_limit:
            raise ValueError("memory_configuration_invalid")
        weights = (
            self.memory_score_similarity_weight,
            self.memory_score_importance_weight,
            self.memory_score_recency_weight,
            self.memory_score_frequency_weight,
            self.memory_score_confidence_weight,
        )
        if self.memory_scoring_policy_version != "score-v1":
            raise ValueError("memory_configuration_invalid")
        if (
            any(not math.isfinite(weight) for weight in weights)
            or sum(weights) <= 0
            or self.memory_job_execution_seconds >= self.memory_job_lease_seconds
        ):
            raise ValueError("memory_configuration_invalid")
        if (
            self.memory_enabled or "memory_max_context_tokens" in self.model_fields_set
        ) and self.memory_max_context_tokens > available:
            raise ValueError("memory_configuration_invalid")
        if (self.memory_agent_tools_enabled or self.memory_user_management_enabled or self.memory_user_mutations_enabled) and not self.memory_knowledge_selection_enabled:
            raise ValueError("memory_control_requires_knowledge_selection")
        if self.memory_user_mutations_enabled and not self.memory_user_management_enabled:
            raise ValueError("memory_control_requires_user_management")
        gated = (
            self.memory_knowledge_admission_enabled,
            self.memory_knowledge_selection_enabled,
            self.memory_consolidation_enabled,
            self.memory_contradiction_automation_enabled,
            self.memory_forgetting_enabled,
            self.memory_lifecycle_worker_enabled,
            self.memory_lifecycle_inspection_enabled,
        )
        if any(gated) and not self.memory_enabled:
            raise ValueError("memory_configuration_invalid")
        if self.memory_experiment_variant != "fixed" and not self.memory_enabled:
            raise ValueError("memory_configuration_invalid")
        if (
            self.memory_contradiction_automation_enabled or self.memory_forgetting_enabled
        ) and not self.memory_lifecycle_worker_enabled:
            raise ValueError("memory_configuration_invalid")
        if self.memory_consolidation_enabled and not self.memory_lifecycle_worker_enabled:
            raise ValueError("memory_configuration_invalid")
        if self.research_enabled and self.research_max_evidence_context_tokens > available:
            raise ValueError("research_configuration_invalid")
        if self.itinerary_proposals_enabled and (
            self.itinerary_proposal_max_input_tokens > available
            or self.itinerary_proposal_max_output_tokens > self.max_response_tokens
        ):
            raise ValueError("itinerary_proposal_configuration_invalid")
        if self.itinerary_proposal_provider_enabled and not self.itinerary_proposals_enabled:
            raise ValueError("itinerary_proposal_configuration_invalid")
        if self.booking_extractions_enabled and (
            self.booking_extraction_max_input_tokens > available
            or self.booking_extraction_max_output_tokens > self.max_response_tokens
        ):
            raise ValueError("booking_extraction_configuration_invalid")
        if self.booking_extraction_provider_enabled and not self.booking_extractions_enabled:
            raise ValueError("booking_extraction_configuration_invalid")
        if self.booking_extraction_generator == "gemini" and (
            not self.booking_extractions_enabled
            or not self.booking_extraction_provider_enabled
            or self.auth_mode != "google_oidc"
            or self.ai_provider.lower() != "gemini"
            or not self.ai_api_key.get_secret_value()
            or self.booking_extraction_storage != "postgres"
        ):
            raise ValueError("booking_extraction_configuration_invalid")
        if (
            self.booking_extractions_enabled
            and self.app_environment not in {"local", "test"}
            and (
                self.booking_extraction_generator != "gemini"
                or self.booking_extraction_storage != "postgres"
                or not self.booking_extraction_provider_enabled
            )
        ):
            raise ValueError("booking_extraction_configuration_invalid")
        if self.itinerary_proposal_generator == "gemini" and (
            not self.itinerary_proposals_enabled
            or not self.itinerary_proposal_provider_enabled
            or self.ai_provider.lower() != "gemini"
            or not self.ai_api_key.get_secret_value()
            or self.itinerary_proposal_storage != "postgres"
        ):
            raise ValueError("itinerary_proposal_configuration_invalid")
        if (
            self.itinerary_proposals_enabled
            and self.app_environment not in {"local", "test"}
            and (
                self.itinerary_proposal_generator != "gemini"
                or self.itinerary_proposal_storage != "postgres"
                or not self.itinerary_proposal_provider_enabled
            )
        ):
            raise ValueError("itinerary_proposal_configuration_invalid")
        if (
            self.itinerary_proposals_enabled
            and self.itinerary_proposal_storage == "memory"
            and self.app_environment not in {"local", "test"}
        ):
            raise ValueError("itinerary_proposal_configuration_invalid")
        if self.iterative_research_enabled and not self.research_enabled:
            raise ValueError("iterative_research_configuration_invalid")
        if (
            self.iterative_max_queries > 3
            or self.iterative_synthesis_reserve_tokens > self.iterative_max_tokens
            or self.iterative_synthesis_reserve_seconds > self.iterative_max_elapsed_seconds
            or self.iterative_synthesis_cost_usd > self.iterative_max_provider_cost_usd
        ):
            raise ValueError("iterative_research_configuration_invalid")
        domains = tuple(domain.lower().rstrip(".") for domain in self.iterative_allowed_domains)
        if (
            domains != self.iterative_allowed_domains
            or len(set(domains)) != len(domains)
            or any(not domain or "." not in domain or ".." in domain for domain in domains)
        ):
            raise ValueError("iterative_research_configuration_invalid")
        decision_weights = (self.decision_feature_preference_weight,)
        domain_gates = (self.travel_enabled, self.shopping_enabled)
        if (
            self.entity_resolution_policy_version != "resolve-v2"
            or self.decision_constraint_policy_version != "constraint-v1"
            or self.decision_ranking_policy_version != "rank-v1"
            or any(not math.isfinite(weight) for weight in decision_weights)
            or self.decision_max_candidates > self.decision_max_comparison_rows
            or self.domain_max_comparison_rows < self.decision_max_candidates
            or any(domain_gates)
            and not self.decision_enabled
        ):
            raise ValueError("decision_configuration_invalid")
        if (
            self.travel_enabled
            and self.travel_places_adapter == "osm_nominatim"
            and (
                not self.travel_provider_policy_approved
                or not self.travel_osm_contact_email
                or "\r" in self.travel_osm_user_agent
                or "\n" in self.travel_osm_user_agent
            )
        ):
            raise ValueError("travel_configuration_invalid")
        if (
            self.shopping_enabled
            and self.shopping_products_adapter == "open_food_facts"
            and (
                not self.shopping_provider_policy_approved
                or not self.shopping_off_user_agent
                or self.shopping_off_base_url.scheme != "https"
                or self.shopping_off_base_url.host
                not in {
                    "world.openfoodfacts.net",
                    "world.openfoodfacts.org",
                }
            )
        ):
            raise ValueError("shopping_configuration_invalid")
        emails = self.auth_allowed_emails
        if self.app_environment not in {"local", "test"} and (
            self.auth_mode != "google_oidc"
            or not self.auth_required
            or not self.auth_audience
            or len(emails) != 1
        ):
            raise ValueError("authentication_configuration_invalid")
        if self.auth_mode == "development" and self.app_environment not in {"local", "test"}:
            raise ValueError("authentication_configuration_invalid")
        if self.auth_mode == "development" and self.auth_required:
            raise ValueError("authentication_configuration_invalid")
        if self.auth_mode == "google_oidc" and (
            not self.auth_required
            or not self.auth_audience
            or len(emails) != 1
            or any(
                not email
                or email != email.strip().lower()
                or email.count("@") != 1
                or any(char.isspace() for char in email)
                or "\r" in email
                or "\n" in email
                for email in emails
            )
            or self.auth_issuer not in {"accounts.google.com", "https://accounts.google.com"}
        ):
            raise ValueError("authentication_configuration_invalid")
        if self.auth_hosted_domain and (
            self.auth_hosted_domain != self.auth_hosted_domain.strip().lower()
            or "." not in self.auth_hosted_domain
            or any(not label or len(label) > 63 for label in self.auth_hosted_domain.split("."))
        ):
            raise ValueError("authentication_configuration_invalid")
        if self.auth_mode == "google_oidc" and any(
            email.rsplit("@", 1)[-1] != "gmail.com"
            and email.rsplit("@", 1)[-1] != self.auth_hosted_domain
            for email in emails
        ):
            raise ValueError("authentication_configuration_invalid")
        if len(set(emails)) != len(emails):
            raise ValueError("authentication_configuration_invalid")
        if self.app_environment in {"staging", "production"} and not self.allowed_origins:
            raise ValueError("authentication_configuration_invalid")
        for origin in self.allowed_origins:
            if (
                origin.username is not None
                or origin.password is not None
                or origin.path not in {None, "/"}
                or origin.query is not None
                or origin.fragment is not None
                or "*" in (origin.host or "")
                or self.app_environment in {"staging", "production"}
                and origin.scheme != "https"
            ):
                raise ValueError("authentication_configuration_invalid")
        return self

    allowed_origins: tuple[AnyHttpUrl, ...] = Field(
        default=(), validation_alias=AliasChoices("ALLOWED_ORIGINS", "CORS_ORIGINS")
    )

    @property
    def cors_origins(self) -> tuple[AnyHttpUrl, ...]:
        """Backward-compatible name for the explicit browser-origin allowlist."""
        return self.allowed_origins

    @property
    def allowed_web_origins(self) -> list[str]:
        """Return browser origins in the form expected by CORS middleware."""
        return [str(origin).rstrip("/") for origin in self.allowed_origins]


@lru_cache
def get_settings() -> Settings:
    """Provide a single settings instance for dependency injection."""
    try:
        return Settings()
    except ValidationError as error:
        if "context_budget_invalid" in str(error):
            raise ContextBudgetInvalidError("context_budget_invalid") from error
        raise


def validate_startup_configuration() -> None:
    """Fail startup when a deployed process lacks an explicit safe environment."""
    cloud_run_service = os.environ.get("K_SERVICE")
    environment = os.environ.get("APP_ENVIRONMENT")
    if cloud_run_service or environment in {"staging", "production"}:
        settings = get_settings()
        if cloud_run_service and settings.app_environment not in {"staging", "production"}:
            raise ValueError("deployed_environment_must_be_explicit")
        if not settings.deployed_persistence_enabled:
            raise ValueError("deployed_polyglot_persistence_required")
