from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from raven_backend.database import (
    create_generation,
    create_rating,
    create_rating_item,
    create_template_in_db,
    delete_rating,
    delete_rating_items_by_rating_id,
    get_rating,
    get_rating_for_generation,
    get_rating_item,
    get_rating_items,
    get_ratings_for_generation,
)
from raven_backend.models import (
    Generation,
    Template,
)


class TestRatingCRUD:
    """Test basic CRUD operations for ratings"""

    def test_create_rating_success(self, test_session, sample_generation):
        """Test creating a rating for a generation"""
        rating = create_rating(sample_generation.id, test_session)

        assert rating.id is not None
        assert rating.generation_id == sample_generation.id
        assert rating.created_at is not None
        assert isinstance(rating.created_at, datetime)

    def test_create_rating_nonexistent_generation(self, test_session):
        """Test creating a rating for a non-existent generation"""
        with pytest.raises(FileNotFoundError, match="Generation not found"):
            create_rating(99999, test_session)

    def test_get_rating_success(self, test_session, sample_rating):
        """Test retrieving a rating by ID"""
        retrieved_rating = get_rating(sample_rating.id, test_session)

        assert retrieved_rating.id == sample_rating.id
        assert retrieved_rating.generation_id == sample_rating.generation_id

    def test_get_rating_not_found(self, test_session):
        """Test retrieving a non-existent rating"""
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            get_rating(99999, test_session)

    def test_get_rating_for_generation_success(
        self, test_session, sample_rating, sample_generation
    ):
        """Test retrieving a rating by generation ID"""
        retrieved_rating = get_rating_for_generation(sample_generation.id, test_session)

        assert retrieved_rating.id == sample_rating.id
        assert retrieved_rating.generation_id == sample_generation.id

    def test_get_rating_for_generation_not_found(self, test_session, sample_generation):
        """Test retrieving rating for generation with no rating"""
        # Create a new generation without a rating
        new_gen = Generation(
            id=2,
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{"test": "schema"}',
            input_text="Test input",
            prompt="Test prompt",
            response='{"result": "test"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
        )
        created_gen = create_generation(new_gen, test_session)

        with pytest.raises(ValueError, match="Rating not found for this Generation"):
            get_rating_for_generation(created_gen.id, test_session)

    def test_get_ratings_for_generation_success(
        self, test_session, sample_rating, sample_generation
    ):
        """Test retrieving all ratings for a generation"""
        ratings = get_ratings_for_generation(sample_generation.id, test_session)

        assert len(ratings) == 1
        assert ratings[0].id == sample_rating.id

    def test_get_ratings_for_generation_multiple(self, test_session, sample_generation):
        """Test retrieving multiple ratings for a generation"""
        # Create multiple ratings for the same generation
        rating1 = create_rating(sample_generation.id, test_session)
        rating2 = create_rating(sample_generation.id, test_session)

        ratings = get_ratings_for_generation(sample_generation.id, test_session)

        assert len(ratings) == 2
        rating_ids = [r.id for r in ratings]
        assert rating1.id in rating_ids
        assert rating2.id in rating_ids

    def test_delete_rating_success(self, test_session, sample_rating):
        """Test deleting a rating"""
        rating_id = sample_rating.id

        result = delete_rating(rating_id, test_session)
        assert result == {"ok": True}

        # Verify it's deleted
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            get_rating(rating_id, test_session)

    def test_delete_rating_not_found(self, test_session):
        """Test deleting a non-existent rating"""
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            delete_rating(99999, test_session)


class TestRatingItemCRUD:
    """Test CRUD operations for rating items"""

    def test_create_rating_item_success(self, test_session, sample_rating):
        """Test creating a rating item"""
        rating_item = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="test_value",
            session=test_session,
            user="test_user",
            accepted=True,
            comments="Test comment",
        )

        assert rating_item.id is not None
        assert rating_item.rating_id == sample_rating.id
        assert rating_item.key == "test_field"
        assert rating_item.value == "test_value"
        assert rating_item.revision == 1
        assert rating_item.accepted
        assert rating_item.comments == "Test comment"
        assert rating_item.created_from == "manual"

    def test_create_rating_item_nonexistent_rating(self, test_session):
        """Test creating a rating item for non-existent rating"""
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            create_rating_item(
                rating_id=99999,
                key="test_field",
                value="test_value",
                session=test_session,
                user="test_user",
            )

    def test_create_rating_item_revision_increment(self, test_session, sample_rating):
        """Test that revision numbers increment correctly"""
        # Create first rating item
        item1 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="value1",
            session=test_session,
            user="test_user",
        )
        assert item1.revision == 1

        # Create second rating item with same key
        item2 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="value2",
            session=test_session,
            user="test_user",
        )
        assert item2.revision == 2

        # Create rating item with different key
        item3 = create_rating_item(
            rating_id=sample_rating.id,
            key="other_field",
            value="value3",
            session=test_session,
            user="test_user",
        )
        assert item3.revision == 1  # Different key, so revision starts at 1

    def test_get_rating_item_success(self, test_session, sample_rating_item):
        """Test retrieving a rating item"""
        retrieved_item = get_rating_item(
            sample_rating_item.rating_id, sample_rating_item.key, test_session
        )

        assert retrieved_item.id == sample_rating_item.id
        assert retrieved_item.key == sample_rating_item.key
        assert retrieved_item.value == sample_rating_item.value

    def test_get_rating_item_latest_revision(self, test_session, sample_rating):
        """Test that get_rating_item returns the latest revision"""
        # Create multiple revisions
        create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="old_value",
            session=test_session,
            user="test_user",
        )
        item2 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="new_value",
            session=test_session,
            user="test_user",
        )

        # Should return the latest revision
        retrieved_item = get_rating_item(sample_rating.id, "test_field", test_session)
        assert retrieved_item.id == item2.id
        assert retrieved_item.value == "new_value"
        assert retrieved_item.revision == 2

    def test_get_rating_item_not_found(self, test_session, sample_rating):
        """Test retrieving non-existent rating item"""
        with pytest.raises(ValueError, match="RatingItem not found"):
            get_rating_item(sample_rating.id, "nonexistent_key", test_session)

    def test_get_rating_items_success(self, test_session, sample_rating):
        """Test retrieving all rating items for a rating"""
        # Create multiple rating items
        create_rating_item(
            rating_id=sample_rating.id,
            key="field1",
            value="value1",
            session=test_session,
            user="test_user",
        )
        create_rating_item(
            rating_id=sample_rating.id,
            key="field2",
            value="value2",
            session=test_session,
            user="test_user",
        )

        items = get_rating_items(sample_rating.id, test_session)

        assert len(items) == 2
        keys = [item.key for item in items]
        assert "field1" in keys
        assert "field2" in keys

    def test_get_rating_items_latest_revisions_only(self, test_session, sample_rating):
        """Test that get_rating_items returns only latest revisions"""
        # Create multiple revisions for same key
        create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="old_value",
            session=test_session,
            user="test_user",
        )
        latest_item = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="new_value",
            session=test_session,
            user="test_user",
        )

        items = get_rating_items(sample_rating.id, test_session)

        assert len(items) == 1
        assert items[0].id == latest_item.id
        assert items[0].value == "new_value"
        assert items[0].revision == 2

    def test_get_rating_items_nonexistent_rating(self, test_session):
        """Test retrieving items for non-existent rating"""
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            get_rating_items(99999, test_session)

    def test_delete_rating_items_by_rating_id(self, test_session, sample_rating):
        """Test deleting all rating items for a rating"""
        # Create multiple rating items
        create_rating_item(
            rating_id=sample_rating.id,
            key="field1",
            value="value1",
            session=test_session,
            user="test_user",
        )
        create_rating_item(
            rating_id=sample_rating.id,
            key="field2",
            value="value2",
            session=test_session,
            user="test_user",
        )

        # Verify items exist
        items_before = get_rating_items(sample_rating.id, test_session)
        assert len(items_before) == 2

        # Delete all items
        result = delete_rating_items_by_rating_id(sample_rating.id, test_session)
        assert result == {"ok": True}

        # Verify items are deleted
        items_after = get_rating_items(sample_rating.id, test_session)
        assert len(items_after) == 0


class TestRatingEndpoints:
    """Test rating API endpoints"""

    def test_create_rating_endpoint(self, client: TestClient, sample_generation):
        """Test creating a rating via API"""
        response = client.post(f"/ratings/{sample_generation.id}")
        assert response.status_code == 200
        data = response.json()
        assert data["generation_id"] == sample_generation.id
        assert "id" in data
        assert "created_at" in data

    def test_create_rating_endpoint_nonexistent_generation(self, client: TestClient):
        """Test creating rating for non-existent generation"""
        response = client.post("/ratings/generations/99999")
        assert response.status_code == 404

    def test_get_rating_endpoint(self, client: TestClient, sample_rating):
        """Test retrieving a rating via API"""
        response = client.get(f"/ratings/{sample_rating.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == sample_rating.id
        assert data["generation_id"] == sample_rating.generation_id

    def test_get_rating_endpoint_not_found(self, client: TestClient):
        """Test retrieving non-existent rating"""
        response = client.get("/ratings/99999")
        assert response.status_code == 404

    def test_get_ratings_for_generation_endpoint(
        self, client: TestClient, sample_generation, sample_rating
    ):
        """Test retrieving ratings for a generation via API"""
        response = client.get(f"/ratings/generations/{sample_generation.id}/ratings")

        assert response.status_code == 200
        data = response.json()
        assert "ratings" in data
        assert len(data["ratings"]) == 1
        assert data["ratings"][0]["id"] == sample_rating.id

    def test_delete_rating_endpoint(self, client: TestClient, sample_rating):
        """Test deleting a rating via API"""
        rating_id = sample_rating.id

        response = client.delete(f"/ratings/{rating_id}")
        assert response.status_code == 200

        # Verify it's deleted
        response = client.get(f"/ratings/{rating_id}")
        assert response.status_code == 404

    def test_delete_rating_endpoint_not_found(self, client: TestClient):
        """Test deleting non-existent rating"""
        response = client.delete("/ratings/99999")
        assert response.status_code == 404

    def test_create_rating_item_endpoint(self, client: TestClient, sample_rating):
        """Test creating a rating item via API"""
        item_data = {
            "key": "test_field",
            "value": "test_value",
            "user": "test_user",
            "accepted": True,
            "comments": "Test comment",
        }

        response = client.post(f"/ratings/{sample_rating.id}/items", json=item_data)

        assert response.status_code == 200
        data = response.json()
        assert data["key"] == "test_field"
        assert data["value"] == "test_value"
        assert data["accepted"]
        assert data["comments"] == "Test comment"
        assert data["revision"] == 1

    def test_create_rating_item_endpoint_nonexistent_rating(self, client: TestClient):
        """Test creating rating item for non-existent rating"""
        item_data = {"key": "test_field", "value": "test_value", "user": "test_user"}

        response = client.post("/ratings/99999/items", json=item_data)
        assert response.status_code == 404

    def test_get_rating_items_endpoint(self, client: TestClient, sample_rating):
        """Test retrieving rating items via API"""
        # Create some rating items first
        client.post(
            f"/ratings/{sample_rating.id}/items",
            json={"key": "field1", "value": "value1", "user": "test_user"},
        )
        client.post(
            f"/ratings/{sample_rating.id}/items",
            json={"key": "field2", "value": "value2", "user": "test_user"},
        )

        response = client.get(f"/ratings/{sample_rating.id}/items")

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        keys = [item["key"] for item in data]
        assert "field1" in keys
        assert "field2" in keys

    def test_get_rating_item_endpoint(self, client: TestClient, sample_rating):
        """Test retrieving a specific rating item via API"""
        # Create a rating item first
        create_response = client.post(
            f"/ratings/{sample_rating.id}/items",
            json={"key": "test_field", "value": "test_value", "user": "test_user"},
        )
        assert create_response.status_code == 200

        response = client.get(f"/ratings/{sample_rating.id}/items/test_field")

        assert response.status_code == 200
        data = response.json()
        assert data["key"] == "test_field"
        assert data["value"] == "test_value"

    def test_get_rating_item_endpoint_not_found(self, client: TestClient, sample_rating):
        """Test retrieving non-existent rating item"""
        response = client.get(f"/ratings/{sample_rating.id}/items/nonexistent_key")
        assert response.status_code == 404


class TestRatingItemRevisions:
    """Test rating item revision functionality"""

    def test_rating_item_revision_tracking(self, test_session, sample_rating):
        """Test that revisions are tracked correctly"""
        # Create first revision
        item1 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="first_value",
            session=test_session,
            user="test_user",
        )
        assert item1.revision == 1

        # Create second revision
        item2 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="second_value",
            session=test_session,
            user="test_user",
            accepted=False,
            deny_reason="Incorrect value",
        )
        assert item2.revision == 2

        # Create third revision
        item3 = create_rating_item(
            rating_id=sample_rating.id,
            key="test_field",
            value="third_value",
            session=test_session,
            user="test_user",
        )
        assert item3.revision == 3

        # Verify latest revision is returned
        latest_item = get_rating_item(sample_rating.id, "test_field", test_session)
        assert latest_item.id == item3.id
        assert latest_item.value == "third_value"
        assert latest_item.revision == 3

    def test_rating_item_different_keys_independent_revisions(self, test_session, sample_rating):
        """Test that different keys have independent revision counters"""
        # Create items with different keys
        item1 = create_rating_item(
            rating_id=sample_rating.id,
            key="field_a",
            value="value_a1",
            session=test_session,
            user="test_user",
        )
        item2 = create_rating_item(
            rating_id=sample_rating.id,
            key="field_b",
            value="value_b1",
            session=test_session,
            user="test_user",
        )

        # Both should have revision 1
        assert item1.revision == 1
        assert item2.revision == 1

        # Create second revision for field_a
        item3 = create_rating_item(
            rating_id=sample_rating.id,
            key="field_a",
            value="value_a2",
            session=test_session,
            user="test_user",
        )
        assert item3.revision == 2

        # field_b should still be at revision 1
        latest_b = get_rating_item(sample_rating.id, "field_b", test_session)
        assert latest_b.revision == 1


class TestRatingItemValidation:
    """Test rating item validation and edge cases"""

    def test_rating_item_optional_fields(self, test_session, sample_rating):
        """Test creating rating item with minimal required fields"""
        item = create_rating_item(
            rating_id=sample_rating.id,
            key="minimal_field",
            value="minimal_value",
            session=test_session,
            user="test_user",
        )

        assert item.key == "minimal_field"
        assert item.value == "minimal_value"
        assert item.accepted  # Default value
        assert item.deny_reason is None
        assert item.comments is None
        assert item.correct_answer is None
        assert item.created_from == "manual"  # Default value

    def test_rating_item_all_fields(self, test_session, sample_rating):
        """Test creating rating item with all fields populated"""
        item = create_rating_item(
            rating_id=sample_rating.id,
            key="complete_field",
            value="extracted_value",
            session=test_session,
            user="test_user",
            accepted=False,
            deny_reason="Incorrect extraction",
            comments="This value seems wrong",
            correct_answer="correct_value",
            created_from="automatic",
        )

        assert item.key == "complete_field"
        assert item.value == "extracted_value"
        assert not item.accepted
        assert item.deny_reason == "Incorrect extraction"
        assert item.comments == "This value seems wrong"
        assert item.correct_answer == "correct_value"
        assert item.created_from == "automatic"

    def test_rating_item_none_value(self, test_session, sample_rating):
        """Test creating rating item with None value"""
        item = create_rating_item(
            rating_id=sample_rating.id,
            key="empty_field",
            value=None,
            session=test_session,
            user="test_user",
        )

        assert item.key == "empty_field"
        assert item.value is None
        assert item.accepted


class TestRatingIntegration:
    """Test integration between ratings and other components"""

    def test_rating_with_template_completion(self, test_session, client: TestClient):
        """Test rating completion based on template fields"""
        # Create a schema with specific fields
        template = Template(
            name="test_schema",
            schema_model_json={
                "properties": {
                    "field1": {"type": "string"},
                    "field2": {"type": "string"},
                    "field3": {"type": "string"},
                }
            },
        )
        created_template = create_template_in_db(template, test_session)

        # Create a generation with this template
        generation = Generation(
            total_duration=1000000,
            load_duration=100000,
            prompt_eval_count=10,
            prompt_eval_duration=500000,
            eval_count=20,
            eval_duration=800000,
            template='{"test": "schema"}',
            input_text="Test input",
            prompt="Test prompt",
            response='{"result": "test"}',
            validation_success=True,
            provider="ollama",
            model="llama3.2:3b",
            template_id=created_template.id,
        )
        created_generation = create_generation(generation, test_session)

        # Create a rating
        rating = create_rating(created_generation.id, test_session)

        # Initially, rating should be incomplete (0/3 fields)
        items = get_rating_items(rating.id, test_session)
        assert len(items) == 0

        # Add rating items one by one
        create_rating_item(rating.id, "field1", "value1", test_session, user="test_user")
        items = get_rating_items(rating.id, test_session)
        assert len(items) == 1

        create_rating_item(rating.id, "field2", "value2", test_session, user="test_user")
        items = get_rating_items(rating.id, test_session)
        assert len(items) == 2

        create_rating_item(rating.id, "field3", "value3", test_session, user="test_user")
        items = get_rating_items(rating.id, test_session)
        assert len(items) == 3  # Now complete (3/3 fields)

    def test_rating_cascade_delete(self, test_session, sample_rating):
        """Test that deleting a rating also deletes its items"""
        # Create rating items
        create_rating_item(sample_rating.id, "field1", "value1", test_session, user="test_user")
        create_rating_item(sample_rating.id, "field2", "value2", test_session, user="test_user")

        # Verify items exist
        items_before = get_rating_items(sample_rating.id, test_session)
        assert len(items_before) == 2

        # Delete the rating
        delete_rating(sample_rating.id, test_session)

        # Verify rating and items are gone
        with pytest.raises(FileNotFoundError, match="Rating not found"):
            get_rating(sample_rating.id, test_session)

        with pytest.raises(FileNotFoundError, match="Rating not found"):
            get_rating_items(sample_rating.id, test_session)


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


@pytest.fixture
def sample_rating(test_session, sample_generation):
    """Create a sample rating for testing"""
    return create_rating(sample_generation.id, test_session)


@pytest.fixture
def sample_rating_item(test_session, sample_rating):
    """Create a sample rating item for testing"""
    return create_rating_item(
        rating_id=sample_rating.id,
        key="test_field",
        value="test_value",
        session=test_session,
        user="test_user",
        accepted=True,
        comments="Test comment",
    )
