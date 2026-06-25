import pytest
import json
from fastapi.testclient import TestClient
from agents.debater import DebateAgent
from main import app, rag_service, agents


client = TestClient(app)


@pytest.fixture(autouse=True)
def mock_llm_calls(monkeypatch):
    """Make debate responses deterministic and local-only during tests."""

    def fake_call_llm(self, prompt):
        return (
            f"{self.country} supports practical climate action. "
            f"My stance: supportive"
        )

    monkeypatch.setattr(DebateAgent, "_call_llm", fake_call_llm)


class TestHealthCheck:
    """Test health check endpoint."""
    
    def test_health_check(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestPoliciesEndpoint:
    """Test policy retrieval endpoints."""
    
    def test_get_usa_policy(self):
        response = client.get("/policies/usa")
        assert response.status_code == 200
        data = response.json()
        assert data["country"] == "USA"
        assert "key_positions" in data
        assert "red_lines" in data
    
    def test_get_eu_policy(self):
        response = client.get("/policies/eu")
        assert response.status_code == 200
        data = response.json()
        assert data["country"] == "EU"
    
    def test_get_china_policy(self):
        response = client.get("/policies/china")
        assert response.status_code == 200
        data = response.json()
        assert data["country"] == "China"
    
    def test_get_invalid_policy(self):
        response = client.get("/policies/invalid")
        assert response.status_code == 404


class TestDebateEndpoint:
    """Test debate simulation endpoint."""
    
    def test_debate_start_single_round(self):
        response = client.post(
            "/debate/start",
            json={"topic": "Carbon tax policy", "rounds": 1}
        )
        assert response.status_code == 200
        data = response.json()
        assert "messages" in data
        assert len(data["messages"]) == 3  # 1 round * 3 agents
    
    def test_debate_start_multiple_rounds(self):
        response = client.post(
            "/debate/start",
            json={"topic": "Renewable energy transition", "rounds": 2}
        )
        assert response.status_code == 200
        data = response.json()
        assert "messages" in data
        assert len(data["messages"]) == 6  # 2 rounds * 3 agents
    
    def test_debate_agent_order(self):
        response = client.post(
            "/debate/start",
            json={"topic": "Test topic", "rounds": 2}
        )
        assert response.status_code == 200
        data = response.json()
        messages = data["messages"]
        
        # Verify agent order: USA, EU, China, USA, EU, China
        expected_order = ["USA", "EU", "China", "USA", "EU", "China"]
        actual_order = [msg["agent"] for msg in messages]
        assert actual_order == expected_order
    
    def test_debate_message_structure(self):
        response = client.post(
            "/debate/start",
            json={"topic": "Test topic", "rounds": 1}
        )
        assert response.status_code == 200
        data = response.json()
        
        for msg in data["messages"]:
            assert "round" in msg
            assert "agent" in msg
            assert "message" in msg
            assert "stance" in msg
            assert "timestamp" in msg
            assert msg["round"] == 1
            assert msg["agent"] in ["USA", "EU", "China"]
            assert msg["stance"] in ["supportive", "opposed", "neutral"]
            assert msg["message"]  # Non-empty message
            assert "T" in msg["timestamp"]  # ISO format check
    
    def test_debate_invalid_rounds(self):
        # Test rounds > 5
        response = client.post(
            "/debate/start",
            json={"topic": "Test", "rounds": 10}
        )
        assert response.status_code == 422
    
    def test_debate_zero_rounds(self):
        # Test rounds < 1
        response = client.post(
            "/debate/start",
            json={"topic": "Test", "rounds": 0}
        )
        assert response.status_code == 422


class TestRAGService:
    """Test RAG service functionality."""
    
    def test_rag_policy_retrieval(self):
        policy = rag_service.get_policy("usa")
        assert policy["country"] == "USA"
        assert len(policy["key_positions"]) > 0
        assert len(policy["red_lines"]) > 0
    
    def test_rag_retrieve_context(self):
        results = rag_service.retrieve(
            query="climate change policy",
            country="usa",
            top_k=3
        )
        assert isinstance(results, list)
        assert len(results) <= 3


class TestFrontendServing:
    """Test frontend file serving."""
    
    def test_serve_index_html(self):
        response = client.get("/")
        assert response.status_code == 200
        assert "text/html" in response.headers.get("content-type", "")
