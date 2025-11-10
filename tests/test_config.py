"""Unit tests for config.py module."""

import pytest
import os
from pydantic import ValidationError


class TestSettings:
    """Test Settings configuration."""

    def test_settings_all_vars(self, monkeypatch):
        """Test settings with all environment variables set."""
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.setenv("VECTOR_BUCKET_NAME", "test-bucket-custom")
        monkeypatch.setenv("VECTOR_INDEX_NAME", "test-index-custom")
        monkeypatch.setenv("ENFORCE_DIMENSION", "true")
        monkeypatch.setenv("INDEX_DIMENSION", "512")

        # Create fresh settings instance
        from src.config import Settings
        settings = Settings()

        assert settings.aws_region == "eu-west-1"
        assert settings.vector_bucket_name == "test-bucket-custom"
        assert settings.index_name == "test-index-custom"
        assert settings.enforce_dimension is True
        assert settings.index_dimension == 512

    def test_settings_minimal(self, monkeypatch):
        """Test settings with only required variables."""
        monkeypatch.setenv("AWS_REGION", "us-east-1")
        monkeypatch.delenv("VECTOR_BUCKET_NAME", raising=False)
        monkeypatch.delenv("VECTOR_INDEX_NAME", raising=False)

        from src.config import Settings
        settings = Settings()
        assert settings.aws_region == "us-east-1"
        assert settings.vector_bucket_name is None
        assert settings.index_name is None

    def test_settings_missing_required(self):
        """Test settings without required AWS_REGION."""
        import os
        from src.config import Settings

        # Temporarily save and remove AWS_REGION
        saved_region = os.environ.pop("AWS_REGION", None)

        try:
            with pytest.raises(ValidationError) as exc_info:
                Settings()

            errors = exc_info.value.errors()
            assert any("AWS_REGION" in str(e) or "aws_region" in str(e).lower() for e in errors)
        finally:
            # Restore AWS_REGION
            if saved_region:
                os.environ["AWS_REGION"] = saved_region

    def test_settings_defaults(self, monkeypatch):
        """Test default values for settings."""
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.delenv("ENFORCE_DIMENSION", raising=False)
        monkeypatch.delenv("INDEX_DIMENSION", raising=False)

        from src.config import Settings
        settings = Settings()
        assert settings.enforce_dimension is True  # Default
        assert settings.index_dimension == 0  # Default

    def test_settings_enforce_dimension_false(self, monkeypatch):
        """Test settings with enforce_dimension set to false."""
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.setenv("ENFORCE_DIMENSION", "false")

        from src.config import Settings
        settings = Settings()
        assert settings.enforce_dimension is False

    def test_settings_custom_dimension(self, monkeypatch):
        """Test settings with custom dimension."""
        monkeypatch.setenv("AWS_REGION", "eu-west-1")
        monkeypatch.setenv("INDEX_DIMENSION", "1024")

        from src.config import Settings
        settings = Settings()
        assert settings.index_dimension == 1024
