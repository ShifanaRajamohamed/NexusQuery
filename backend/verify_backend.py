import os
import sys
import time
import requests

BASE_URL = os.getenv("NEXUSQUERY_API_URL", "http://localhost:8000")


def run_tests() -> int:
    print("---------------------------------------------")
    print("NexusQuery AI: Backend API Validation Suite")
    print("---------------------------------------------")

    try:
        r = requests.get(f"{BASE_URL}/health", timeout=5)
        if r.status_code == 200 and r.json().get("database") == "connected":
            print(f"[OK] Health check: {r.json()}")
        else:
            print(f"[FAIL] Health check failed ({r.status_code}): {r.text}")
            return 1
    except Exception as exc:
        print(f"[FAIL] Could not connect to {BASE_URL}: {exc}")
        return 1

    username = f"tester_{int(time.time())}"
    email = f"{username}@nexusquery.ai"
    reg_payload = {
        "username": username,
        "email": email,
        "password": "testpassword123",
        "department": "Engineering",
    }

    r = requests.post(f"{BASE_URL}/api/auth/register", json=reg_payload, timeout=10)
    if r.status_code == 201 and r.json().get("role") == "Employee":
        print(f"[OK] User registration: {username} (role=Employee)")
    else:
        print(f"[FAIL] Registration failed ({r.status_code}): {r.text}")
        return 1

    r = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"username_or_email": email, "password": "testpassword123"},
        timeout=10,
    )
    if r.status_code != 200:
        print(f"[FAIL] Login failed: {r.text}")
        return 1
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    print("[OK] JWT authentication succeeded")

    r = requests.get(f"{BASE_URL}/api/auth/me", headers=headers, timeout=10)
    if r.status_code == 200 and r.json().get("email") == email:
        print("[OK] Profile check succeeded")
    else:
        print(f"[FAIL] Profile check failed: {r.text}")
        return 1

    r = requests.post(
        f"{BASE_URL}/api/knowledge/upload",
        headers=headers,
        data={"department": "Engineering", "tags": "validation", "permission": "Public"},
        files={"file": ("validation_sample.txt", b"NexusQuery production validation document.", "text/plain")},
        timeout=15,
    )
    if r.status_code == 201:
        print(f"[OK] Knowledge upload & embedding succeeded (id={r.json()['id']})")
    else:
        print(f"[FAIL] Knowledge upload failed ({r.status_code}): {r.text}")
        return 1

    r = requests.post(
        f"{BASE_URL}/api/chat/query",
        headers=headers,
        json={"query": "NexusQuery production validation"},
        timeout=15,
    )
    if r.status_code == 200:
        res = r.json()
        print(f"[OK] Hybrid search succeeded (citations={len(res.get('citations', []))})")
    else:
        print(f"[FAIL] Hybrid search failed ({r.status_code}): {r.text}")
        return 1

    print("---------------------------------------------")
    print("[OK] ALL VALIDATION CHECKS PASSED!")
    print("---------------------------------------------")
    return 0


if __name__ == "__main__":
    sys.exit(run_tests())
