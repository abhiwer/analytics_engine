import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.mark.anyio
async def test_root(client):
    """Test root endpoint."""
    response = await client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


@pytest.mark.anyio
async def test_health(client):
    """Test health endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.anyio
async def test_get_currencies(client):
    """Test get currencies endpoint."""
    response = await client.get("/api/utils/currencies")
    assert response.status_code == 200
    data = response.json()
    assert "currencies" in data
    assert len(data["currencies"]) > 0


@pytest.mark.anyio
async def test_get_categories(client):
    """Test get categories endpoint."""
    response = await client.get("/api/utils/categories")
    assert response.status_code == 200
    data = response.json()
    assert "categories" in data
    assert "crypto" in data["categories"]


@pytest.mark.anyio
async def test_get_sectors(client):
    """Test get sectors endpoint."""
    response = await client.get("/api/utils/sectors")
    assert response.status_code == 200
    data = response.json()
    assert "sectors" in data
    assert len(data["sectors"]) > 0


@pytest.mark.anyio
async def test_get_dates(client):
    """Test get dates endpoint."""
    response = await client.get("/api/utils/dates?days=7")
    assert response.status_code == 200
    data = response.json()
    assert "date_range" in data
    assert len(data["date_range"]) == 7


@pytest.mark.anyio
async def test_analytics_top_performers(client):
    """Test analytics top performers endpoint."""
    response = await client.get("/api/analytics/top-performers?category=crypto&limit=5")
    assert response.status_code == 200
    data = response.json()
    assert "period" in data
    assert "data" in data
