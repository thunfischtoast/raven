from fastapi.testclient import TestClient


class TestReportsCRUD:
    """Test CRUD operations for reports"""

    def test_create_report(self, client: TestClient, sample_report_data):
        """Test creating a new report"""
        response = client.post("/reports/", json=sample_report_data)

        assert response.status_code == 200
        data = response.json()

        assert data["text"] == sample_report_data["text"]
        assert data["hash"] == sample_report_data["hash"]
        assert data["patient_id"] == sample_report_data["patient_id"]
        assert data["modality"] == sample_report_data["modality"]
        assert data["id"] is not None
        assert "date" in data

    def test_get_report(self, client: TestClient, created_report):
        """Test retrieving a specific report"""
        report_id = created_report["id"]

        response = client.get(f"/reports/{report_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == report_id
        assert data["text"] == created_report["text"]

    def test_get_nonexistent_report(self, client: TestClient):
        """Test retrieving a non-existent report"""
        response = client.get("/reports/99999")

        assert response.status_code == 404

    def test_list_reports_empty(self, client: TestClient):
        """Test listing reports when none exist"""
        response = client.get("/reports/")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 0
        assert data["count"] == 0
        assert data["offset"] == 0
        assert data["items"] == []

    def test_list_reports_with_data(self, client: TestClient, created_report):
        """Test listing reports when data exists"""
        response = client.get("/reports/")

        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1
        assert data["count"] == 1
        assert len(data["items"]) == 1
        assert data["items"][0]["id"] == created_report["id"]

    def test_list_reports_pagination(self, client: TestClient, sample_report_data):
        """Test pagination in report listing"""
        # Create multiple reports
        for i in range(5):
            report_data = sample_report_data.copy()
            report_data["hash"] = f"hash_{i}"
            report_data["patient_id"] = f"PAT{i:03d}"
            client.post("/reports/", json=report_data)

        # Test first page
        response = client.get("/reports/?offset=0&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["count"] == 2
        assert len(data["items"]) == 2

        # Test second page
        response = client.get("/reports/?offset=2&limit=2")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 5
        assert data["count"] == 2
        assert data["offset"] == 2

    def test_delete_report(self, client: TestClient, created_report):
        """Test deleting a report"""
        report_id = created_report["id"]

        response = client.delete(f"/reports/{report_id}")
        assert response.status_code == 200

        # Verify it's deleted
        response = client.get(f"/reports/{report_id}")
        assert response.status_code == 404

    def test_delete_nonexistent_report(self, client: TestClient):
        """Test deleting a non-existent report"""
        response = client.delete("/reports/99999")
        assert response.status_code == 404


class TestReportCollections:
    """Test collection-related operations"""

    def test_create_collection(self, client: TestClient, sample_collection_data):
        """Test creating a new collection"""
        response = client.post("/reports/collections/", json=sample_collection_data)

        assert response.status_code == 200
        data = response.json()
        assert data["name"] == sample_collection_data["name"]
        assert data["is_public"] == sample_collection_data["is_public"]
        assert data["id"] is not None

    def test_get_collection(self, client: TestClient, created_collection):
        """Test retrieving a specific collection"""
        collection_id = created_collection["id"]

        response = client.get(f"/reports/collections/{collection_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == collection_id
        assert data["name"] == created_collection["name"]

    def test_list_collections(self, client: TestClient, created_collection):
        """Test listing all collections"""
        response = client.get("/reports/collections/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(col["id"] == created_collection["id"] for col in data)

    def test_delete_collection(self, client: TestClient, created_collection):
        """Test deleting a collection"""
        collection_id = created_collection["id"]

        response = client.delete(f"/reports/collections/{collection_id}")
        assert response.status_code == 200

        # Verify it's deleted
        response = client.get(f"/reports/collections/{collection_id}")
        assert response.status_code == 404

    def test_add_report_to_collection(self, client: TestClient, created_report, created_collection):
        """Test adding a report to a collection"""
        report_id = created_report["id"]
        collection_id = created_collection["id"]

        response = client.post(f"/reports/collections/{collection_id}/reports/{report_id}")
        assert response.status_code == 200

        # Verify the relationship exists by getting the collection
        response = client.get(f"/reports/collections/{collection_id}")
        assert response.status_code == 200
        data = response.json()
        # Check if the report is in the collection (depending on your implementation)
        assert data["reports"][0]["id"] == report_id

    def test_remove_report_from_collection(
        self, client: TestClient, created_report, created_collection
    ):
        """Test removing a report from a collection"""
        report_id = created_report["id"]
        collection_id = created_collection["id"]

        # First add it
        client.post(f"/reports/collections/{collection_id}/reports/{report_id}")

        # Then remove it
        response = client.delete(f"/reports/collections/{collection_id}/reports/{report_id}")
        assert response.status_code == 200


class TestReportValidation:
    """Test data validation and edge cases"""

    def test_create_report_duplicate_hash(
        self, client: TestClient, sample_report_data, created_report
    ):
        """Test creating a report with duplicate hash"""
        # Try to create another report with the same hash
        response = client.post("/reports/", json=sample_report_data)

        # This should fail due to unique constraint
        assert response.status_code in [400, 409, 422]

    def test_list_reports_invalid_pagination(self, client: TestClient):
        """Test pagination with invalid parameters"""

        # Test limit too high
        response = client.get("/reports/?limit=101")
        assert response.status_code == 422

        # Test negative offset
        response = client.get("/reports/?offset=-1")
        assert response.status_code == 422
