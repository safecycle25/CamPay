import pytest
import httpx
from asgiref.wsgi import WsgiToAsgi
from src.main import app, generate_new_did_and_key, issue_vc, ISSUER_DID

@pytest.mark.asyncio
async def test_home_page():
    """Test the home page redirects to Google login."""
    asgi_app = WsgiToAsgi(app)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=asgi_app), base_url="http://test") as client:
        response = await client.get("/")
        assert response.status_code == 302
        assert "/login/google" in response.headers["location"]

@pytest.mark.asyncio
async def test_risk_score_endpoint_unauthorized():
    """Test the /risk-score endpoint requires authorization."""
    asgi_app = WsgiToAsgi(app)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=asgi_app), base_url="http://test") as client:
        response = await client.post("/risk-score", json={"transaction": [1, 10]})
        assert response.status_code == 401
        assert response.json() == {"error": "Unauthorized"}

@pytest.mark.asyncio
async def test_did_and_vc():
    """Test digital identity and verifiable credential functions."""
    subject_did, _ = generate_new_did_and_key()
    assert subject_did.startswith("did:key:")
    vc = await issue_vc(subject_did, {'test': 'data'})
    assert isinstance(vc, str)

@pytest.mark.asyncio
async def test_verify_identity_endpoint():
    """Test the /verify-identity endpoint."""
    subject_did, _ = generate_new_did_and_key()
    asgi_app = WsgiToAsgi(app)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=asgi_app), base_url="http://test") as client:
        response = await client.post("/verify-identity", json={"did": subject_did})
        assert response.status_code == 200
        response_data = response.json()
        assert response_data["status"] == "verified"
        assert isinstance(response_data["vc"], str)
