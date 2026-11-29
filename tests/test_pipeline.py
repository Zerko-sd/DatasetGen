"""
Integration tests for the DatasetGen pipeline.

These tests verify:
1. OllamaClient connectivity and JSON extraction
2. Agent instantiation and prompt loading
3. Full pipeline execution (requires Ollama + Docker running)
"""

import json
import pytest

from datasetgen.clients.ollama_client import OllamaClient
from datasetgen.config import settings


# ── OllamaClient Tests ──────────────────────────────────────


class TestOllamaClient:
    """Test the Ollama client functionality."""

    @pytest.fixture
    def client(self):
        return OllamaClient(host=settings.ollama_host, timeout=60)

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Verify Ollama is reachable."""
        result = await client.health_check()
        assert result is True, "Ollama is not running. Start it with: ollama serve"

    @pytest.mark.asyncio
    async def test_list_models(self, client):
        """Verify we can list available models."""
        models = await client.list_models()
        assert len(models) > 0, "No models found. Pull one with: ollama pull qwen3.5:9b"

    @pytest.mark.asyncio
    async def test_generate_simple(self, client):
        """Verify basic text generation works."""
        response = await client.generate(
            prompt="Reply with exactly: hello",
            system_prompt="You reply with the exact text requested, nothing else.",
            model=settings.ollama_model,
        )
        assert len(response) > 0

    @pytest.mark.asyncio
    async def test_generate_json(self, client):
        """Verify JSON generation and extraction works."""
        response = await client.generate_json(
            prompt='Return a JSON object with exactly this: {"status": "ok", "count": 42}',
            system_prompt="You output only valid JSON. No explanations.",
            model=settings.ollama_model,
        )
        assert isinstance(response, dict)
        assert "status" in response

    def test_extract_json_from_code_fence(self):
        """Test JSON extraction from markdown code fences."""
        text = '```json\n{"key": "value"}\n```'
        result = OllamaClient._extract_json(text)
        assert result == {"key": "value"}

    def test_extract_json_raw(self):
        """Test JSON extraction from raw text."""
        text = 'Here is the result: {"name": "test", "count": 5}'
        result = OllamaClient._extract_json(text)
        assert result["name"] == "test"
        assert result["count"] == 5

    def test_extract_json_with_think_tags(self):
        """Test JSON extraction with qwen3.5 thinking tags."""
        text = '<think>Let me think...</think>\n{"result": true}'
        result = OllamaClient._extract_json(text)
        assert result["result"] is True

    def test_extract_json_raises_on_no_json(self):
        """Test that ValueError is raised when no JSON is found."""
        with pytest.raises(ValueError, match="No JSON object"):
            OllamaClient._extract_json("This is just plain text.")


# ── Agent Tests ─────────────────────────────────────────────


class TestAgentInit:
    """Test that agents can be instantiated and prompts load correctly."""

    @pytest.fixture
    def client(self):
        return OllamaClient(host=settings.ollama_host)

    def test_task_generator_init(self, client):
        from datasetgen.agents.task_generator import TaskGeneratorAgent

        agent = TaskGeneratorAgent(client=client)
        assert agent.agent_name == "TaskGenerator"
        assert agent._template is not None

    def test_solution_generator_init(self, client):
        from datasetgen.agents.solution_generator import SolutionGeneratorAgent

        agent = SolutionGeneratorAgent(client=client)
        assert agent.agent_name == "SolutionGenerator"
        assert agent._template is not None

    def test_test_generator_init(self, client):
        from datasetgen.agents.test_generator import TestGeneratorAgent

        agent = TestGeneratorAgent(client=client)
        assert agent.agent_name == "TestGenerator"
        assert agent._template is not None

    def test_reviewer_init(self, client):
        from datasetgen.agents.reviewer import ReviewerAgent

        agent = ReviewerAgent(client=client)
        assert agent.agent_name == "Reviewer"
        assert agent._template is not None

    def test_validator_init(self):
        from datasetgen.agents.validator import ValidatorAgent
        from datasetgen.sandbox.executor import Executor

        # Validator doesn't need a real client
        agent = ValidatorAgent(executor=Executor.__new__(Executor), client=None)
        assert agent.agent_name == "Validator"

    def test_task_generator_prompt_renders(self, client):
        from datasetgen.agents.task_generator import TaskGeneratorAgent

        agent = TaskGeneratorAgent(client=client)
        rendered = agent._render_prompt(topic="python", difficulty="Hard")
        assert "python" in rendered
        assert "Hard" in rendered


# ── Config Tests ────────────────────────────────────────────


class TestConfig:
    """Test configuration loading."""

    def test_settings_loaded(self):
        assert settings.ollama_host.startswith("http")
        assert settings.ollama_model is not None
        assert settings.ollama_timeout > 0

    def test_prompts_dir_exists(self):
        assert settings.prompts_dir.exists()
        assert (settings.prompts_dir / "task.md").exists()
        assert (settings.prompts_dir / "solution.md").exists()
        assert (settings.prompts_dir / "tests.md").exists()
        assert (settings.prompts_dir / "reviewer.md").exists()
