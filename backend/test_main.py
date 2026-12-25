import os
os.environ.update(DATABASE_URL="sqlite:///./test.db", REVIEWER_EMAIL="r@x.com", REVIEWER_PASSWORD="password123")
if os.path.exists("test.db"): os.remove("test.db")
from fastapi.testclient import TestClient
from main import app
c = TestClient(app)

def auth(email):
    t = c.post("/api/login", json={"email": email, "password": "password123"}).json()["token"]
    return {"Authorization": f"Bearer {t}"}

def test_roles_and_export():
    c.post("/api/register", json={"email": "e@x.com", "password": "password123"})
    e, r = auth("e@x.com"), auth("r@x.com")
    i = c.post("/api/items", headers=e, json={"prompt": "2+2?", "answer": "4"}).json()
    assert c.get("/api/export", headers=e).status_code == 403
    c.patch(f"/api/items/{i['id']}", headers=r, json={"status": "approved"})
    assert "2+2?" in c.get("/api/export", headers=r).text
