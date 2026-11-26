"""Tests for environment-backed application settings."""

import base64
from pathlib import Path

import pytest
from pydantic import ValidationError

from personal_ai.settings import Settings


def test_settings_load_from_example_file() -> None:
    """The committed example file is complete enough for local startup."""
    example_file = Path(__file__).parents[1] / ".env.example"

    settings = Settings(_env_file=example_file)

    assert settings.ai_provider == "gemini"
    assert settings.ai_model == "gemini-2.5-flash"
    assert settings.ai_api_key.get_secret_value() == ""
    assert settings.persistence_local_postgres_dsn.get_secret_value().startswith("postgresql://")
    assert settings.persistence_local_dynamodb_endpoint == "http://127.0.0.1:8000"
    assert settings.request_timeout_seconds == 30
    assert settings.max_context_tokens == 32768
    assert not settings.context_inspection_enabled
    assert settings.iterative_allowed_domains == ("example.org",)
    assert settings.inference_profile == "offline_fake"
    assert settings.inference_cost_mode == "offline_fake"
    assert not settings.memory_enabled
    assert not settings.retrieval_enabled
    assert not settings.deployed_persistence_enabled
    assert settings.allowed_web_origins == ["http://localhost:3000"]


def test_process_environment_overrides_example_without_shell_sourcing(monkeypatch) -> None:
    monkeypatch.setenv("ITERATIVE_ALLOWED_DOMAINS", '["override.example"]')
    example_file = Path(__file__).parents[1] / ".env.example"
    assert Settings(_env_file=example_file).iterative_allowed_domains == ("override.example",)


def test_deployed_persistence_uses_capability_names_and_reads_legacy_environment(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "fake")
    monkeypatch.setenv("AI_MODEL", "test-synthetic-model")
    monkeypatch.setenv("APP_ENVIRONMENT", "staging")
    monkeypatch.setenv("AUTH_MODE", "google_oidc")
    monkeypatch.setenv("AUTH_REQUIRED", "true")
    monkeypatch.setenv("AUTH_AUDIENCE", "test-client")
    monkeypatch.setenv("AUTH_ALLOWED_EMAILS", '["owner@gmail.com"]')
    monkeypatch.setenv("ALLOWED_ORIGINS", '["https://example.test"]')
    monkeypatch.setenv(
        "DEPLOYED_NEON_RUNTIME_DSN",
        "postgresql://new-pooler.example.neon.tech/db?sslmode=verify-full",
    )
    monkeypatch.setenv("DEPLOYED_DYNAMODB_ROLE_ARN", "arn:aws:iam::123456789012:role/PasTest")
    monkeypatch.setenv("DEPLOYED_DYNAMODB_IDENTITY_TOKEN_AUDIENCE", "https://example.test/identity")
    monkeypatch.setenv("P10_NEON_RUNTIME_DSN", "postgresql://legacy.example/db")
    monkeypatch.setenv("P10_CLOUD_ADAPTERS_CONFIGURED", "false")
    monkeypatch.setenv("DEPLOYED_PERSISTENCE_ENABLED", "true")
    settings = Settings(_env_file=None)

    assert settings.deployed_persistence_enabled is True
    assert settings.deployed_neon_runtime_dsn.get_secret_value() == (
        "postgresql://new-pooler.example.neon.tech/db?sslmode=verify-full"
    )


def test_deployed_persistence_reads_legacy_environment_aliases(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "fake")
    monkeypatch.setenv("AI_MODEL", "test-synthetic-model")
    monkeypatch.setenv("APP_ENVIRONMENT", "staging")
    monkeypatch.setenv("AUTH_MODE", "google_oidc")
    monkeypatch.setenv("AUTH_REQUIRED", "true")
    monkeypatch.setenv("AUTH_AUDIENCE", "test-client")
    monkeypatch.setenv("AUTH_ALLOWED_EMAILS", '["owner@gmail.com"]')
    monkeypatch.setenv("ALLOWED_ORIGINS", '["https://example.test"]')
    monkeypatch.setenv("P10_CLOUD_ADAPTERS_CONFIGURED", "true")
    monkeypatch.setenv(
        "P10_NEON_RUNTIME_DSN",
        "postgresql://legacy-pooler.example.neon.tech/db?sslmode=verify-full",
    )
    monkeypatch.setenv("P10_DYNAMODB_ROLE_ARN", "arn:aws:iam::123456789012:role/PasTest")
    monkeypatch.setenv("P10_DYNAMODB_IDENTITY_TOKEN_AUDIENCE", "https://example.test/identity")
    monkeypatch.setenv("P10_NEON_POOL_MAX_SIZE", "3")
    settings = Settings(_env_file=None)

    assert settings.deployed_persistence_enabled is True
    assert settings.deployed_neon_pool_max_size == 3


def test_provider_usage_stale_threshold_exceeds_longest_provider_timeout():
    settings = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_model="synthetic",
        request_timeout_seconds=300,
    )
    assert settings.provider_usage_stale_attempt_seconds == 360

    with pytest.raises(ValidationError, match="provider_usage_stale_attempt_timeout_unsafe"):
        Settings(
            _env_file=None,
            ai_provider="gemini",
            ai_model="synthetic",
            request_timeout_seconds=300,
            provider_usage_stale_attempt_seconds=359,
        )


def test_production_refuses_development_authentication() -> None:
    with pytest.raises(ValidationError, match="authentication_configuration_invalid"):
        Settings(
            ai_provider="gemini",
            ai_model="gemini-2.5-flash",
            app_environment="production",
            allowed_origins=("https://personal.example",),
        )


def test_oidc_production_requires_one_allowlisted_verified_account() -> None:
    settings = Settings(
        ai_provider="gemini",
        ai_model="gemini-2.5-flash",
        app_environment="production",
        auth_mode="google_oidc",
        auth_required=True,
        auth_audience="client-id.apps.googleusercontent.com",
        auth_allowed_emails=("owner@gmail.com",),
        allowed_origins=("https://personal.example",),
    )

    assert settings.auth_required
    assert settings.auth_allowed_emails == ("owner@gmail.com",)


@pytest.mark.parametrize(
    "origin",
    [
        "http://personal.example",
        "https://personal.example/path",
        "https://personal.example/?query=1",
        "https://personal.example/#fragment",
        "https://user:password@personal.example",
        "https://*.example",
    ],
)
def test_deployed_origins_must_be_exact_https_origins(origin) -> None:
    with pytest.raises(ValidationError, match="authentication_configuration_invalid"):
        Settings(
            _env_file=None,
            ai_provider="gemini",
            ai_model="synthetic",
            app_environment="production",
            auth_mode="google_oidc",
            auth_required=True,
            auth_audience="client",
            auth_allowed_emails=("owner@gmail.com",),
            allowed_origins=(origin,),
        )


def test_deployed_runtime_requires_explicit_polyglot_persistence(monkeypatch) -> None:
    from personal_ai.settings import validate_startup_configuration

    configured = Settings(
        _env_file=None,
        ai_provider="gemini",
        ai_model="synthetic",
        app_environment="staging",
        auth_mode="google_oidc",
        auth_required=True,
        auth_audience="client",
        auth_allowed_emails=("owner@gmail.com",),
        allowed_origins=("https://personal.example",),
    )
    monkeypatch.setenv("APP_ENVIRONMENT", "staging")
    monkeypatch.setattr("personal_ai.settings.get_settings", lambda: configured)
    with pytest.raises(ValueError, match="deployed_polyglot_persistence_required"):
        validate_startup_configuration()


def test_required_authentication_cannot_silently_use_development_identity() -> None:
    with pytest.raises(ValidationError, match="authentication_configuration_invalid"):
        Settings(_env_file=None, ai_provider="fake", ai_model="test", auth_required=True)


def test_health_context_requires_separate_hosted_service_identity_and_defaults_off() -> None:
    defaults = Settings(_env_file=None, ai_provider="fake", ai_model="test")
    assert defaults.health_context_enabled is False

    with pytest.raises(ValidationError, match="health_context_identity_configuration_required"):
        Settings(
            _env_file=None,
            ai_provider="fake",
            ai_model="test",
            health_context_enabled=True,
        )

    configured = Settings(
        _env_file=None,
        ai_provider="fake",
        ai_model="test",
        auth_mode="google_oidc",
        auth_required=True,
        auth_audience="client-id.apps.googleusercontent.com",
        auth_allowed_emails=("owner@gmail.com",),
        health_context_enabled=True,
        health_context_base_url="https://health.example.test",
        health_context_service_audience="https://health.example.test",
        health_context_service_account="personal-ai@example.iam.gserviceaccount.com",
    )
    assert configured.health_context_enabled is True


def test_federation_choice_handles_require_a_stable_hmac_key_when_enabled() -> None:
    with pytest.raises(ValidationError, match="federation_choice_hmac_key_required"):
        Settings(
            _env_file=None,
            ai_provider="fake",
            ai_model="test",
            app_environment="test",
            travel_federation_enabled=True,
        )

    configured = Settings(
        _env_file=None,
        ai_provider="fake",
        ai_model="test",
        app_environment="test",
        travel_federation_enabled=True,
        federation_choice_hmac_key="synthetic-federation-choice-key-32",
    )
    assert len(configured.federation_choice_hmac_key.get_secret_value()) >= 32


def test_external_dispatch_signer_rejects_partial_or_malformed_configuration() -> None:
    with pytest.raises(ValidationError, match="external_dispatch_signer_configuration_incomplete"):
        Settings(
            _env_file=None,
            ai_provider="fake",
            ai_model="test",
            external_dispatch_grant_key_id="key-1",
        )

    with pytest.raises(ValidationError, match="external_dispatch_signer_configuration_invalid"):
        Settings(
            _env_file=None,
            ai_provider="fake",
            ai_model="test",
            external_dispatch_grant_key_id="key-1",
            external_dispatch_grant_private_key=base64.urlsafe_b64encode(b"short")
            .decode()
            .rstrip("="),
        )

    valid_key = base64.urlsafe_b64encode(bytes(32)).decode().rstrip("=")
    with pytest.raises(ValidationError, match="external_dispatch_signer_configuration_invalid"):
        Settings(
            _env_file=None,
            ai_provider="fake",
            ai_model="test",
            external_dispatch_grant_key_id="key-1",
            external_dispatch_grant_private_key=f"{valid_key}!!!!",
        )


def test_external_dispatch_signer_accepts_complete_ed25519_configuration() -> None:
    settings = Settings(
        _env_file=None,
        ai_provider="fake",
        ai_model="test",
        external_dispatch_grant_key_id="key-1",
        external_dispatch_grant_private_key=base64.urlsafe_b64encode(bytes(32))
        .decode()
        .rstrip("="),
    )

    assert settings.external_dispatch_grant_key_id == "key-1"
