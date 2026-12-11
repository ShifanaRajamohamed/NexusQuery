import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Configure isolated temporary database & data directory before importing app modules.
_TMP_DIR = tempfile.mkdtemp(prefix="nexusquery_test_")
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR) / 'test.db'}"
os.environ["DATA_DIR"] = _TMP_DIR
os.environ["FAISS_INDEX_PATH"] = str(Path(_TMP_DIR) / "faiss_index")
os.environ["JWT_SECRET_KEY"] = "test-secret-key-at-least-32-characters-long"
os.environ["BOOTSTRAP_ADMIN"] = "true"
os.environ["DEFAULT_ADMIN_EMAIL"] = "admin@nexusquery.ai"
os.environ["DEFAULT_ADMIN_PASSWORD"] = "admin123"

from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _login(client: TestClient, identifier: str, password: str) -> dict:
    res = client.post(
        "/api/auth/login",
        json={"username_or_email": identifier, "password": password},
    )
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_endpoint(client: TestClient):
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_register_assigns_employee_and_prevents_escalation(client: TestClient):
    res = client.post(
        "/api/auth/register",
        json={
            "username": "alice_eng",
            "email": "alice@nexusquery.ai",
            "password": "password123",
            "department": "Engineering",
            "role": "Admin",
        },
    )
    assert res.status_code == 201, res.text
    assert res.json()["role"] == "Employee"

    emp_headers = _login(client, "alice@nexusquery.ai", "password123")
    admin_check = client.get("/api/admin/users", headers=emp_headers)
    assert admin_check.status_code == 403


def test_change_password_and_refresh_token(client: TestClient):
    client.post(
        "/api/auth/register",
        json={
            "username": "bob_hr",
            "email": "bob@nexusquery.ai",
            "password": "oldpassword",
            "department": "HR",
        },
    )
    login_res = client.post(
        "/api/auth/login",
        json={"username_or_email": "bob@nexusquery.ai", "password": "oldpassword"},
    )
    assert login_res.status_code == 200
    tokens = login_res.json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    refresh_res = client.post(
        "/api/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()

    change_res = client.post(
        "/api/auth/change-password",
        headers=headers,
        json={"current_password": "oldpassword", "new_password": "newpassword123"},
    )
    assert change_res.status_code == 200

    new_login = client.post(
        "/api/auth/login",
        json={"username_or_email": "bob@nexusquery.ai", "password": "newpassword123"},
    )
    assert new_login.status_code == 200


def test_knowledge_upload_and_permission_isolation_in_search(client: TestClient):
    admin_headers = _login(client, "admin@nexusquery.ai", "admin123")
    hr_headers = _login(client, "bob@nexusquery.ai", "newpassword123")

    secret_res = client.post(
        "/api/knowledge/upload",
        headers=admin_headers,
        data={"department": "Engineering", "tags": "secret", "permission": "Admin"},
        files={"file": ("admin_only.txt", b"QuantumVaultSecretCode9911 is restricted to admins.", "text/plain")},
    )
    assert secret_res.status_code == 201, secret_res.text

    public_res = client.post(
        "/api/knowledge/upload",
        headers=admin_headers,
        data={"department": "HR", "tags": "leave", "permission": "Public"},
        files={"file": ("leave_policy.txt", b"Employees receive 25 days of paid time off annually.", "text/plain")},
    )
    assert public_res.status_code == 201, public_res.text

    # HR employee must NOT receive Admin-only document in RAG search
    hr_search = client.post(
        "/api/chat/query",
        headers=hr_headers,
        json={"query": "QuantumVaultSecretCode9911"},
    )
    assert hr_search.status_code == 200
    hr_titles = [c["title"] for c in hr_search.json()["citations"]]
    assert "admin_only.txt" not in hr_titles

    # Admin DOES receive Admin-only document
    admin_search = client.post(
        "/api/chat/query",
        headers=admin_headers,
        json={"query": "QuantumVaultSecretCode9911"},
    )
    assert admin_search.status_code == 200
    admin_titles = [c["title"] for c in admin_search.json()["citations"]]
    assert "admin_only.txt" in admin_titles


def test_feed_votes_and_bookmarks(client: TestClient):
    headers = _login(client, "alice@nexusquery.ai", "password123")

    post_res = client.post(
        "/api/feed/post",
        headers=headers,
        json={
            "title": "Deployment Checklist",
            "content": "Run tests and verify /health before deploying.",
            "type": "Post",
            "tags": "deploy,ops",
        },
    )
    assert post_res.status_code == 200
    post_id = post_res.json()["id"]

    vote_res = client.post(
        f"/api/feed/posts/{post_id}/vote",
        headers=headers,
        params={"vote_type": "upvote"},
    )
    assert vote_res.status_code == 200
    assert vote_res.json()["upvotes"] == 1
    assert vote_res.json()["has_upvoted"] is True

    bm_res = client.post(f"/api/feed/posts/{post_id}/bookmark", headers=headers)
    assert bm_res.status_code == 200
    assert bm_res.json()["bookmarks"] == 1
    assert bm_res.json()["has_bookmarked"] is True

    feed_res = client.get("/api/feed/posts", headers=headers)
    assert feed_res.status_code == 200
    matched = [p for p in feed_res.json() if p["id"] == post_id][0]
    assert matched["has_upvoted"] is True
    assert matched["has_bookmarked"] is True


def test_git_and_wiki_demo_connectors_and_traversal_guard(client: TestClient):
    admin_headers = _login(client, "admin@nexusquery.ai", "admin123")

    git_res = client.post(
        "/api/git/connect",
        headers=admin_headers,
        json={"name": "demo-repo", "clone_url": "demo://sample-repo"},
    )
    assert git_res.status_code == 201, git_res.text
    repo_id = git_res.json()["id"]

    traversal_res = client.get(
        f"/api/git/{repo_id}/file",
        headers=admin_headers,
        params={"path": "../../app/config.py"},
    )
    assert traversal_res.status_code == 403

    wiki_res = client.post(
        "/api/wiki/connect",
        headers=admin_headers,
        json={"title": "Demo Wiki", "type": "Wiki", "source_url": "demo://wiki"},
    )
    assert wiki_res.status_code == 201, wiki_res.text


def test_httponly_cookie_auth_and_rejects_query_refresh():
    with TestClient(app) as cookie_client:
        login_res = cookie_client.post(
            "/api/auth/login",
            json={"username_or_email": "admin@nexusquery.ai", "password": "admin123"},
        )
        assert login_res.status_code == 200
        assert "nexus_access_token" in cookie_client.cookies
        assert "nexus_refresh_token" in cookie_client.cookies

        me_res = cookie_client.get("/api/auth/me")
        assert me_res.status_code == 200
        assert me_res.json()["email"] == "admin@nexusquery.ai"

        refresh_res = cookie_client.post("/api/auth/refresh")
        assert refresh_res.status_code == 200

        logout_res = cookie_client.post("/api/auth/logout")
        assert logout_res.status_code == 200

        after_logout = cookie_client.get("/api/auth/me")
        assert after_logout.status_code == 401

    with TestClient(app) as anon_client:
        # Refresh token must not be accepted via URL query parameter.
        bad_refresh = anon_client.post("/api/auth/refresh?refresh_token=some-token")
        assert bad_refresh.status_code == 401

        # Legacy unauthenticated password reset endpoint must not exist.
        removed_reset = anon_client.post(
            "/api/auth/reset-password",
            json={"email": "admin@nexusquery.ai", "new_password": "hacked"},
        )
        assert removed_reset.status_code == 404

        # Invalid department must fail schema validation.
        bad_dept = anon_client.post(
            "/api/auth/register",
            json={
                "username": "bad_dept_user",
                "email": "baddept@nexusquery.ai",
                "password": "password123",
                "department": "Executive",
            },
        )
        assert bad_dept.status_code == 422

