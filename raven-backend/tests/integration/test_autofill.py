import pytest
from fastapi.testclient import TestClient

from raven_backend.database import (
    create_generation,
    create_rating,
    create_rating_item,
    create_report_text,
    create_template_in_db,
)
from raven_backend.models import (
    Generation,
    ReportText,
    Template,
)


@pytest.fixture
def sample_template(test_session):
    """Create a sample template for testing"""
    template = Template(
        name="test_template",
        schema_model_json={
            "properties": {
                "field1": {"title": "Field 1", "type": "string"},
                "field2": {"title": "Field 2", "type": "string"},
                "field3": {"title": "Field 3", "type": "string"},
            },
            "required": ["field1", "field2", "field3"],
            "title": "test_template",
            "type": "object",
        },
    )
    return create_template_in_db(template, test_session)


@pytest.fixture
def sample_report(test_session):
    """Create a sample report text for testing"""
    report = ReportText(
        text="This is a test report text for autofill testing",
        hash="test_hash_123",
        patient_id="PATIENT_001",
        modality="CT",
    )
    return create_report_text(report, test_session)


@pytest.fixture
def sample_generation_with_report_and_template(test_session, sample_report, sample_template):
    """Create a generation linked to both report and template"""
    generation = Generation(
        total_duration=1000000,
        load_duration=100000,
        prompt_eval_count=10,
        prompt_eval_duration=500000,
        eval_count=20,
        eval_duration=800000,
        template='{ "properties": { "field1": { "title": "Field 1", "type": "string" }, "field2": { "title": "Field 2", "type": "string" }, "field3": { "title": "Field 3", "type": "string" } }, "required": [ "field1", "field2", "field3" ], "title": "test_template", "type": "object" }',
        input_text="Test input text",
        prompt="Test prompt",
        response='{"field1": "value1", "field2": "value2", "field3": "value3"}',
        validation_success=True,
        provider="ollama",
        model="llama3.2:3b",
        report_id=sample_report.id,
        template_id=sample_template.id,
    )
    return create_generation(generation, test_session)


class TestAutoFillRatingItems:
    """Test auto-fill rating items functionality"""

    def test_auto_fill_rating_items_endpoint_basic(
        self, client: TestClient, test_session, sample_generation_with_report_and_template
    ):
        """Test basic auto-fill endpoint functionality"""
        # Create a rating for the generation
        rating = create_rating(sample_generation_with_report_and_template.id, test_session)

        # Call the auto-fill endpoint with dry_run=True
        response = client.post(f"/ratings/{rating.id}/auto-fill?dry_run=true&user=test_user")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should return empty list since there are no other ratings to copy from
        assert len(data) == 0

    def test_auto_fill_rating_items_no_missing_items(
        self,
        client: TestClient,
        test_session,
        sample_generation_with_report_and_template,
        sample_template,
    ):
        """Test auto-fill when all rating items already exist"""
        # Create a rating for the generation
        rating = create_rating(sample_generation_with_report_and_template.id, test_session)

        # Create rating items for all template fields
        create_rating_item(rating.id, "field1", "value1", test_session, user="test_user")
        create_rating_item(rating.id, "field2", "value2", test_session, user="test_user")
        create_rating_item(rating.id, "field3", "value3", test_session, user="test_user")

        # Call the auto-fill endpoint
        response = client.post(f"/ratings/{rating.id}/auto-fill?user=test_user")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should return empty list since no items are missing
        assert len(data) == 0

    def test_auto_fill_rating_items_invalid_rating(self, client: TestClient):
        """Test auto-fill with non-existent rating ID"""
        response = client.post("/ratings/99999/auto-fill?user=test_user")

        assert response.status_code == 404
        assert "Rating not found" in response.json()["detail"]

    def test_auto_fill_rating_items_generation_without_report_or_template(
        self, client: TestClient, test_session
    ):
        """Test auto-fill with generation that lacks report_id or template_id"""
        # Create a generation without report_id or template_id
        generation = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{"test": "template"}',
            input_text="Test input",
            prompt="Test prompt",
            response='{"result": "test"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            # Note: no report_id or template_id
        )
        created_generation = create_generation(generation, test_session)
        rating = create_rating(created_generation.id, test_session)

        response = client.post(f"/ratings/{rating.id}/auto-fill?user=test_user")

        assert response.status_code == 500
        assert "Internal server error" in response.json()["detail"]

    def test_auto_fill_rating_items_with_matching_values(
        self, client: TestClient, test_session, sample_report, sample_template
    ):
        """Test auto-fill when there's an existing generation with complete rating and matching response values"""
        # Create first generation with complete rating
        first_generation = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{ "properties": { "field1": { "title": "Field 1", "type": "string" }, "field2": { "title": "Field 2", "type": "string" }, "field3": { "title": "Field 3", "type": "string" } }, "required": [ "field1", "field2", "field3" ], "title": "test_template", "type": "object" }',
            input_text="Test input text 1",
            prompt="Test prompt 1",
            response='{"field1": "apple", "field2": "banana", "field3": "cherry"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_first_generation = create_generation(first_generation, test_session)

        # Create rating and rating items for first generation
        first_rating = create_rating(created_first_generation.id, test_session)
        create_rating_item(
            first_rating.id,
            "field1",
            "apple",
            test_session,
            user="test_user",
            accepted=True,
            comments="Good value",
        )
        create_rating_item(
            first_rating.id,
            "field2",
            "banana",
            test_session,
            user="test_user",
            accepted=True,
            comments="Correct",
        )
        create_rating_item(
            first_rating.id,
            "field3",
            "cherry",
            test_session,
            user="test_user",
            accepted=True,
            comments="Perfect",
        )

        # Create second generation with same response values but no rating items
        second_generation = Generation(
            total_duration=1200000,
            load_duration=120000,
            prompt_eval_count=12,
            prompt_eval_duration=600000,
            eval_count=25,
            eval_duration=900000,
            template='{"properties": {"field1": {"type": "string"},"field2": {"type": "string"},"field3": {"type": "string"}}}',
            input_text="Test input text 1",
            prompt="Test prompt 1",
            response='{"field1": "apple", "field2": "banana", "field3": "cherry"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_second_generation = create_generation(second_generation, test_session)

        # Create rating for second generation (but no rating items yet)
        second_rating = create_rating(created_second_generation.id, test_session)

        # Call auto-fill on the second rating
        response = client.post(f"/ratings/{second_rating.id}/auto-fill?user=test_user")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should return 3 rating items (one for each field)
        assert len(data) == 3

        # Check that all fields are present
        returned_keys = {item["key"] for item in data}
        assert returned_keys == {"field1", "field2", "field3"}

        # Check that values match the response
        for item in data:
            if item["key"] == "field1":
                assert item["value"] == "apple"
                assert item["accepted"]
                assert item["comments"] == "Good value"
            elif item["key"] == "field2":
                assert item["value"] == "banana"
                assert item["accepted"]
                assert item["comments"] == "Correct"
            elif item["key"] == "field3":
                assert item["value"] == "cherry"
                assert item["accepted"]
                assert item["comments"] == "Perfect"

        # Verify that the created_from indicates auto-fill
        for item in data:
            assert item["created_from"].startswith("auto_fill_from_rating_")

    def test_auto_fill_rating_items_with_partial_matching_values(
        self, client: TestClient, test_session, sample_report, sample_template
    ):
        """Test auto-fill when only some fields have matching values from existing ratings"""
        # Create first generation with complete rating
        first_generation = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{ "properties": { "field1": { "title": "Field 1", "type": "string" }, "field2": { "title": "Field 2", "type": "string" }, "field3": { "title": "Field 3", "type": "string" } }, "required": [ "field1", "field2", "field3" ], "title": "test_template", "type": "object" }',
            input_text="Test input text 1",
            prompt="Test prompt 1",
            response='{"field1": "apple", "field2": "banana", "field3": "cherry"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_first_generation = create_generation(first_generation, test_session)

        # Create rating and rating items for first generation (only field1 and field2)
        first_rating = create_rating(created_first_generation.id, test_session)
        create_rating_item(
            first_rating.id,
            "field1",
            "apple",
            test_session,
            user="test_user",
            accepted=True,
            comments="Good apple",
        )
        create_rating_item(
            first_rating.id,
            "field2",
            "banana",
            test_session,
            user="test_user",
            accepted=False,
            deny_reason="Wrong fruit",
            correct_answer="orange",
        )
        # Note: field3 is intentionally missing from first rating

        # Create second generation with partial matching values
        second_generation = Generation(
            total_duration=1200000,
            load_duration=120000,
            prompt_eval_count=12,
            prompt_eval_duration=600000,
            eval_count=25,
            eval_duration=900000,
            template='{"properties": {"field1": {"type": "string"},"field2": {"type": "string"},"field3": {"type": "string"}}}',
            input_text="Test input text 2",
            prompt="Test prompt 2",
            response='{"field1": "apple", "field2": "grape", "field3": "cherry"}',  # field1 matches, field2 doesn't, field3 has no reference
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_second_generation = create_generation(second_generation, test_session)

        # Create rating for second generation (but no rating items yet)
        second_rating = create_rating(created_second_generation.id, test_session)

        # Call auto-fill on the second rating
        response = client.post(f"/ratings/{second_rating.id}/auto-fill?user=test_user")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should return only 1 rating item (field1 matches exactly)
        assert len(data) == 1

        # Check that only field1 is present (exact match)
        returned_keys = {item["key"] for item in data}
        assert returned_keys == {"field1"}

        # Check field1 values
        field1_item = next(item for item in data if item["key"] == "field1")
        assert field1_item["value"] == "apple"
        assert field1_item["accepted"]
        assert field1_item["comments"] == "Good apple"
        assert field1_item["created_from"].startswith("auto_fill_from_rating_")

        # field2 should not be auto-filled because values don't match ("grape" vs "banana")
        # field3 should not be auto-filled because there's no reference rating item for it

    def test_auto_fill_rating_items_with_correct_answer_match(
        self, client: TestClient, test_session, sample_report, sample_template
    ):
        """Test auto-fill when generation 2 value matches the correct_answer from generation 1"""
        # Create first generation with rating items that have correct_answer values
        first_generation = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{ "properties": { "field1": { "title": "Field 1", "type": "string" }, "field2": { "title": "Field 2", "type": "string" }, "field3": { "title": "Field 3", "type": "string" } }, "required": [ "field1", "field2", "field3" ], "title": "test_template", "type": "object" }',
            input_text="Test input text 1",
            prompt="Test prompt 1",
            response='{"field1": "wrong_apple", "field2": "wrong_banana", "field3": "wrong_cherry"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_first_generation = create_generation(first_generation, test_session)

        # Create rating and rating items for first generation with correct_answer values
        first_rating = create_rating(created_first_generation.id, test_session)
        create_rating_item(
            first_rating.id,
            "field1",
            "wrong_apple",
            test_session,
            user="test_user",
            accepted=False,
            deny_reason="Incorrect value",
            correct_answer="apple",
            comments="Should be apple",
        )
        create_rating_item(
            first_rating.id,
            "field2",
            "wrong_banana",
            test_session,
            user="test_user",
            accepted=False,
            deny_reason="Incorrect value",
            correct_answer="banana",
            comments="Should be banana",
        )
        create_rating_item(
            first_rating.id,
            "field3",
            "wrong_cherry",
            test_session,
            user="test_user",
            accepted=False,
            deny_reason="Incorrect value",
            correct_answer="cherry",
            comments="Should be cherry",
        )

        # Create second generation where values match the correct_answer from first generation
        second_generation = Generation(
            total_duration=1200000,
            load_duration=120000,
            prompt_eval_count=12,
            prompt_eval_duration=600000,
            eval_count=25,
            eval_duration=900000,
            template='{"properties": {"field1": {"type": "string"},"field2": {"type": "string"},"field3": {"type": "string"}}}',
            input_text="Test input text 2",
            prompt="Test prompt 2",
            response='{"field1": "apple", "field2": "banana", "field3": "cherry"}',  # These match correct_answer values from first generation
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            report_id=sample_report.id,
            template_id=sample_template.id,
        )
        created_second_generation = create_generation(second_generation, test_session)

        # Create rating for second generation (but no rating items yet)
        second_rating = create_rating(created_second_generation.id, test_session)

        # Call auto-fill on the second rating
        response = client.post(f"/ratings/{second_rating.id}/auto-fill?user=test_user")

        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        # Should return 3 rating items (all fields match correct_answer values)
        assert len(data) == 3

        # Check that all fields are present
        returned_keys = {item["key"] for item in data}
        assert returned_keys == {"field1", "field2", "field3"}

        # Check that values are set to the current generation's values (which match correct_answer)
        # and that they are marked as accepted=True
        for item in data:
            if item["key"] == "field1":
                assert item["value"] == "apple"  # Current generation's value
                assert item["accepted"]  # Should be accepted since it matches correct_answer
                assert item["comments"] == "Should be apple"  # Original comments preserved
                assert item["correct_answer"] == "apple"  # Original correct_answer preserved
            elif item["key"] == "field2":
                assert item["value"] == "banana"
                assert item["accepted"]
                assert item["comments"] == "Should be banana"
                assert item["correct_answer"] == "banana"
            elif item["key"] == "field3":
                assert item["value"] == "cherry"
                assert item["accepted"]
                assert item["comments"] == "Should be cherry"
                assert item["correct_answer"] == "cherry"

        # Verify that the created_from indicates auto-fill with correct_answer_match
        for item in data:
            assert item["created_from"].endswith("_correct_answer_match")
