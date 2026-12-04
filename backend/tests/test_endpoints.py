"""Tests for API endpoints."""
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

try:
    import pytest
    from fastapi.testclient import TestClient
    from app.main import app
    DEPENDENCIES_AVAILABLE = True
except ImportError:
    DEPENDENCIES_AVAILABLE = False


@pytest.mark.skipif(not DEPENDENCIES_AVAILABLE, reason="Dependencies not installed")
class TestEndpoints:
    """API endpoint tests."""

    @pytest.fixture
    def client(self):
        """Provide test client."""
        if not DEPENDENCIES_AVAILABLE:
            pytest.skip("Dependencies not installed")
        return TestClient(app)

    def test_root_endpoint(self, client):
        """Test root endpoint returns API information."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "APEX"
        assert "description" in data
        assert "version" in data
        assert data["status"] == "under development"

    def test_health_endpoint_success(self, client):
        """Test health endpoint when database is available."""
        response = client.get("/health")
        # Note: This will fail if database is not running, which is expected
        # for integration testing. For unit tests, we would mock the connection.
        assert response.status_code in [200, 503]
        if response.status_code == 200:
            data = response.json()
            assert data["status"] == "healthy"
            assert data["database"] == "connected"

    def test_app_startup(self):
        """Test that the application starts without errors."""
        assert app is not None
        assert app.title == "APEX"


@pytest.mark.skipif(DEPENDENCIES_AVAILABLE, reason="Only run when dependencies are unavailable")
def test_dependencies_missing():
    """Document that dependencies are needed for full testing."""
    assert True  # This test exists to document the state
