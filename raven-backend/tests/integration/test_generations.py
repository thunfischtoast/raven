import os
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from raven_backend.database import (
    create_generation,
    create_prompting_strategy,
    create_report_text,
    create_template_in_db,
)
from raven_backend.models import (
    Generation,
    PromptingStrategy,
    ReportText,
    Template,
)
from raven_backend.routers.generations import ALLOWED_PROMPTING_STRATEGIES


@pytest.fixture
def test_strategy_file():
    """Create a test prompting-strategy module on disk AND register it in
    the allowlist, so routes that import it via the registry succeed. Both
    the file and the registry entry are torn down in cleanup."""
    filename = "test_strategy.py"
    strategy_dir = "raven_backend/promptingStrategy"
    os.makedirs(strategy_dir, exist_ok=True)
    path = f"{strategy_dir}/{filename}"
    with open(path, "w") as f:
        f.write(
            "def create_prompt(input_text, template):\n"
            '    return f"Generate JSON for: {input_text} using template: {template}"\n'
        )
    ALLOWED_PROMPTING_STRATEGIES[filename] = "raven_backend.promptingStrategy.test_strategy"
    try:
        yield filename
    finally:
        ALLOWED_PROMPTING_STRATEGIES.pop(filename, None)
        if os.path.exists(path):
            os.remove(path)


class TestGenerationsMetadata:
    """Test generation metadata retrieval"""

    def test_get_generations_metadata_empty(self, client: TestClient):
        """Test getting generations metadata when none exist"""
        response = client.get("/generations/")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["count"] == 0
        assert data["offset"] == 0
        assert data["generations"] == []

    def test_get_generations_metadata_with_data(
        self, client: TestClient, test_session, sample_generation
    ):
        """Test getting generations metadata when data exists"""
        response = client.get("/generations/")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["count"] == 1
        assert len(data["generations"]) == 1
        assert data["generations"][0]["id"] == sample_generation.id

    def test_get_generations_metadata_pagination(self, client: TestClient, test_session):
        """Test pagination in generations metadata"""
        # Create multiple generations
        for i in range(5):
            generation = Generation(
                total_duration=1000000 + i,
                load_duration=100000,
                prompt_eval_count=10,
                prompt_eval_duration=500000,
                eval_count=20,
                eval_duration=800000,
                template='{"test": "schema"}',
                input_text=f"Test input {i}",
                prompt=f"Test prompt {i}",
                response=f'{{"result": "test {i}"}}',
                validation_success=True,
                provider="ollama",
                model="llama3.2:3b",
            )
            create_generation(generation, test_session)

        # Test first page
        response = client.get("/generations/?offset=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["count"] == 2
        assert len(data["generations"]) == 2

        # Test second page
        response = client.get("/generations/?offset=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["count"] == 2
        assert data["offset"] == 2

    def test_get_generations_metadata_filters(self, client: TestClient, test_session):
        """Test filtering generations metadata"""
        # Create generations with different providers and models
        gen1 = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{"test": "schema"}',
            input_text="Test input 1",
            prompt="Test prompt 1",
            response='{"result": "test 1"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
        )
        gen2 = Generation(
            total_duration=2000000,
            load_duration=200000,
            prompt_eval_count=15,
            prompt_eval_duration=600000,
            eval_count=25,
            eval_duration=900000,
            template='{"test": "schema"}',
            input_text="Test input 2",
            prompt="Test prompt 2",
            response='{"result": "test 2"}',
            validation_success=True,
            provider="ollama_server",
            model="llama3.3:70b",
        )
        create_generation(gen1, test_session)
        create_generation(gen2, test_session)

        # Test provider filter
        response = client.get("/generations/?provider=ollama")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["generations"][0]["provider"] == "ollama"

        # Test model filter
        response = client.get("/generations/?model=llama3.3:70b")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["generations"][0]["model"] == "llama3.3:70b"

    def test_get_generations_metadata_sorting(self, client: TestClient, test_session):
        """Test sorting generations metadata"""
        # Create generations with different creation times
        for i in range(3):
            generation = Generation(
                total_duration=1000000 + i,
                load_duration=100000,
                prompt_eval_count=10,
                prompt_eval_duration=500000,
                eval_count=20,
                eval_duration=800000,
                template='{"test": "schema"}',
                input_text=f"Test input {i}",
                prompt=f"Test prompt {i}",
                response=f'{{"result": "test {i}"}}',
                validation_success=True,
                provider="ollama",
                model=f"model_{i}",
            )
            create_generation(generation, test_session)

        # Test sorting by model ascending
        response = client.get("/generations/?sort_by=model&sort_order=asc")
        assert response.status_code == 200
        data = response.json()
        models = [gen["model"] for gen in data["generations"]]
        assert models == sorted(models)

        # Test sorting by model descending
        response = client.get("/generations/?sort_by=model&sort_order=desc")
        assert response.status_code == 200
        data = response.json()
        models = [gen["model"] for gen in data["generations"]]
        assert models == sorted(models, reverse=True)

    def test_get_generations_metadata_invalid_sort(self, client: TestClient):
        """Test invalid sort parameters"""
        response = client.get("/generations/?sort_by=invalid_field")
        assert response.status_code == 400

        response = client.get("/generations/?sort_order=invalid_order")
        assert response.status_code == 400


class TestGenerationRetrieval:
    """Test individual generation retrieval"""

    def test_get_generation_success(self, client: TestClient, sample_generation):
        """Test retrieving a specific generation"""
        response = client.get(f"/generations/{sample_generation.id}")

        assert response.status_code == 200
        data = response.json()
        assert "result_parsed" in data
        assert "generation" in data
        assert data["generation"]["id"] == sample_generation.id

    def test_get_generation_not_found(self, client: TestClient):
        """Test retrieving a non-existent generation"""
        response = client.get("/generations/99999")

        assert response.status_code == 404


class TestGenerationCreation:
    """Test generation creation via the generate endpoint"""

    @patch("raven_backend.routers.generations.ollama.generate")
    @patch("raven_backend.routers.generations.check_ollama_available")
    def test_generate_with_template_and_report(
        self, mock_check, mock_generate, client: TestClient, test_session, test_strategy_file
    ):
        """Test generation with template_id and report_id"""
        # Setup mocks
        mock_check.return_value = True
        mock_generate.return_value = {
            "total_duration": 1000000,
            "load_duration": 100000,
            "prompt_eval_count": 10,
            "prompt_eval_duration": 500000,
            "eval_count": 20,
            "eval_duration": 800000,
            "response": '{"test_field": "test_value"}',
        }

        # Create test data
        template = Template(
            name="test_template",
            schema_model_json={"properties": {"test_field": {"type": "string"}}},
        )
        create_template_in_db(template, test_session)

        report = ReportText(text="Test report text", hash="test_hash", patient_id="PAT001")
        create_report_text(report, test_session)

        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        generate_data = {
            "template_id": template.id,
            "report_id": report.id,
            "prompting_id": strategy.id,
            "provider": "ollama",
            "model": "llama3.2:3b",
        }

        response = client.post("/generations/generate", json=generate_data)

        assert response.status_code == 200
        data = response.json()
        assert "result_parsed" in data
        assert "generation" in data
        assert data["generation"]["provider"] == "ollama"
        assert data["generation"]["model"] == "llama3.2:3b"
        assert data["generation"]["validation_success"]

    def test_generate_missing_prompting_strategy(self, client: TestClient):
        """Test generation with missing prompting strategy file"""
        generate_data = {
            "input_text": "Test input",
            "template": '{"test": "schema"}',
            "prompting_id": 999,  # Non-existent strategy
            "provider": "ollama",
            "model": "llama3.2:3b",
        }

        response = client.post("/generations/generate", json=generate_data)
        assert response.status_code == 404  # Strategy not found

    def test_generate_invalid_provider(self, client: TestClient, test_session):
        """Test generation with invalid provider"""
        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        generate_data = {
            "input_text": "Test input",
            "template": '{"test": "schema"}',
            "prompting_id": strategy.id,
            "provider": "invalid_provider",
            "model": "llama3.2:3b",
        }

        response = client.post("/generations/generate", json=generate_data)
        assert response.status_code == 422  # Validation error


class TestBackgroundGeneration:
    """Test background generation functionality"""

    @patch("raven_backend.routers.generations._generate_task_with_tracking")
    def test_generate_background_success(
        self, mock_task, client: TestClient, test_session, test_strategy_file
    ):
        """Test queuing a background generation task"""
        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        generate_data = {
            "input_text": "Test input",
            "template": '{"test": "schema"}',
            "prompting_id": strategy.id,
            "provider": "ollama",
            "model": "llama3.2:3b",
        }

        response = client.post("/generations/generate_background", json=generate_data)

        assert response.status_code == 200
        data = response.json()
        assert "task_id" in data
        assert data["message"] == "Generation task queued"

    @patch("raven_backend.routers.generations._generate_collection_task")
    def test_generate_collection_background(
        self, mock_task, client: TestClient, test_session, created_collection, created_report
    ):
        """Test queuing collection generation"""
        # Add report to collection first
        client.post(
            f"/reports/collections/{created_collection['id']}/reports/{created_report['id']}"
        )

        template = Template(
            name="test_template",
            schema_model_json={"properties": {"test_field": {"type": "string"}}},
        )
        create_template_in_db(template, test_session)

        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        response = client.post(
            f"/generations/collections/{created_collection['id']}",
            json={
                "collection_id": created_collection["id"],
                "template_id": template.id,
                "prompting_id": strategy.id,
                "provider": "ollama_server",
                "model": "llama3.2:3b",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "task_id" in data
        assert data["collection_id"] == created_collection["id"]
        assert data["queued_reports"] == 1


class TestTokenCounting:
    """Test token counting functionality"""

    def test_get_token_count_success(self, client: TestClient, test_session, test_strategy_file):
        """Test token counting for supported models"""
        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        token_data = {
            "input_text": "Test input text",
            "template": '{"test": "schema"}',
            "model": "llama3.3:70b",
            "prompting_id": strategy.id,
        }

        response = client.post("/generations/get_token_count", json=token_data)

        assert response.status_code == 200
        data = response.json()
        assert "token_count" in data
        assert "input_text" in data
        assert "model" in data
        assert data["model"] == "llama3.3:70b"
        assert isinstance(data["token_count"], int)
        assert data["token_count"] > 0

    def test_get_token_count_unregistered_strategy(self, client: TestClient, test_session):
        """When the DB row points at a strategy file not in the allowlist, the
        endpoint must refuse to import it (404). Previously this test passed
        because the file-existence check returned 422, but the real contract is
        the registry."""
        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        token_data = {
            "input_text": "Test input text",
            "template": '{"test": "schema"}',
            "model": "unsupported_model",
            "prompting_id": strategy.id,
        }

        response = client.post("/generations/get_token_count", json=token_data)
        assert response.status_code == 404

    def test_get_token_count_missing_fields(self, client: TestClient):
        """Test token counting with missing required fields"""
        # Missing input_text
        response = client.post(
            "/generations/get_token_count",
            json={"template": '{"test": "schema"}', "model": "llama3.3:70b"},
        )
        assert response.status_code == 400

        # Missing model
        response = client.post(
            "/generations/get_token_count",
            json={"input_text": "Test input", "template": '{"test": "schema"}'},
        )
        assert response.status_code == 400

        # Missing template
        response = client.post(
            "/generations/get_token_count",
            json={"input_text": "Test input", "model": "llama3.3:70b"},
        )
        assert response.status_code == 400


class TestGenerationDeletion:
    """Test generation deletion"""

    def test_delete_generation_success(self, client: TestClient, sample_generation):
        """Test successful generation deletion"""
        generation_id = sample_generation.id

        response = client.delete(f"/generations/{generation_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "Generation deleted successfully"

        # Verify it's deleted
        response = client.get(f"/generations/{generation_id}")
        assert response.status_code == 404

    def test_delete_generation_not_found(self, client: TestClient):
        """Test deleting a non-existent generation"""
        response = client.delete("/generations/99999")
        assert response.status_code == 404


class TestGenerationValidation:
    """Test generation data validation and edge cases"""

    def test_generate_model_validation(self, client: TestClient):
        """Test GenerateModel validation"""
        # Missing both template and template_id
        response = client.post(
            "/generations/generate",
            json={
                "input_text": "Test input",
                "prompting_id": 1,
                "provider": "ollama",
                "model": "llama3.2:3b",
            },
        )
        assert response.status_code == 422

        # Missing both input_text and report_id
        response = client.post(
            "/generations/generate",
            json={
                "template": '{"test": "schema"}',
                "prompting_id": 1,
                "provider": "ollama",
                "model": "llama3.2:3b",
            },
        )
        assert response.status_code == 422

    @patch("raven_backend.routers.generations.ollama.generate")
    @patch("raven_backend.routers.generations.check_ollama_available")
    def test_json_parsing_and_repair(
        self, mock_check, mock_generate, client: TestClient, test_session, test_strategy_file
    ):
        """Test JSON parsing and repair functionality"""
        mock_check.return_value = True
        # Test with broken JSON that needs repair
        mock_generate.return_value = {
            "total_duration": 1000000,
            "load_duration": 100000,
            "prompt_eval_count": 10,
            "prompt_eval_duration": 500000,
            "eval_count": 20,
            "eval_duration": 800000,
            "response": '{"test_field": "test_value"',  # Missing closing brace
        }

        strategy = PromptingStrategy(filename="test_strategy", author="test_author")
        create_prompting_strategy(strategy, test_session)

        generate_data = {
            "input_text": "Test input",
            "template": '{"properties": {"test_field": {"type": "string"}}}',
            "prompting_id": strategy.id,
            "provider": "ollama",
            "model": "llama3.2:3b",
        }

        response = client.post("/generations/generate", json=generate_data)

        # Should still succeed due to JSON repair
        assert response.status_code == 200
        data = response.json()
        assert "result_parsed" in data
        assert "generation" in data


# Fixtures for test data
@pytest.fixture
def sample_generation(test_session):
    """Create a sample generation for testing"""
    generation = Generation(
        total_duration=1000000,
        load_duration=100000,
        prompt_eval_count=10,
        prompt_eval_duration=500000,
        eval_count=20,
        eval_duration=800000,
        template='{"test": "schema"}',
        input_text="Test input text",
        prompt="Test prompt",
        response='{"result": "test"}',
        validation_success=True,
        provider="ollama",
        model="llama3.2:3b",
    )
    return create_generation(generation, test_session)
