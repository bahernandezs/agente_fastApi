# tests/test_api.py
import os
import pytest
from unittest.mock import patch


# ---------------------------------------------------------------------------
# Tests unitarios para validate_env_vars
# ---------------------------------------------------------------------------

class TestValidateEnvVars:
    """Tests unitarios para la función validate_env_vars de main.py."""

    def test_raises_when_gemini_api_key_missing(self):
        """Debe lanzar ValueError cuando GEMINI_API_KEY no está definida."""
        from main import validate_env_vars

        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError) as exc_info:
                validate_env_vars()
        assert "GEMINI_API_KEY" in str(exc_info.value)

    def test_no_exception_when_key_present(self):
        """No debe lanzar excepción cuando GEMINI_API_KEY está presente."""
        from main import validate_env_vars

        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}, clear=True):
            validate_env_vars()  # no debe lanzar
