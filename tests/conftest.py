# tests/conftest.py
import pytest
from unittest.mock import MagicMock, patch


@pytest.fixture
def mock_agent():
    """Fixture que retorna un mock del agente LangGraph."""
    agent = MagicMock()
    agent.invoke.return_value = {
        "messages": [MagicMock(content="Respuesta de prueba del agente.")]
    }
    return agent


@pytest.fixture
def test_client(mock_agent):
    """Fixture que retorna un TestClient de FastAPI con el agente mockeado."""
    with patch("main.build_agent", return_value=mock_agent), \
         patch("main.ChatGoogleGenerativeAI"), \
         patch.dict("os.environ", {"GEMINI_API_KEY": "test-key"}):
        from fastapi.testclient import TestClient
        import main
        main.agent = mock_agent
        client = TestClient(main.app)
        yield client
