from fastapi.testclient import TestClient
from app.main import app


def test_end_to_end_journey():
    with TestClient(app) as client:
        # 1. Health check
        r = client.get("/api/health")
        assert r.status_code == 200
        assert r.json()["status"] == "healthy"

        # 2. Anonymous session
        r = client.post("/api/users/session")
        assert r.status_code == 200
        uid = r.json()["id"]
        assert uid.startswith("anon_")

        # 3. Cold-start onboarding (3 interests)
        r = client.post(
            "/api/users/onboarding",
            json={"user_id": uid, "interests": ["Smartphones & Tech", "Audio & Music", "College & Study"]},
        )
        assert r.status_code == 200
        assert r.json()["onboarding_completed"] is True

        # 4. Initial recommendations
        r = client.get(f"/api/recommendations?user_id={uid}&limit=8")
        assert r.status_code == 200
        recs = r.json()
        assert len(recs) == 8

        # 5. Live Learning Engine: Love a Gaming product -> profile adapts
        r = client.post(
            "/api/interactions",
            json={"user_id": uid, "product_id": "prod_06", "action": "love"},
        )
        assert r.status_code == 200
        assert r.json()["category_weights"]["Gaming & Esports"] > 0

        # 6. Save for later & retrieve saved
        r = client.post(
            "/api/interactions",
            json={"user_id": uid, "product_id": "prod_11", "action": "save"},
        )
        assert r.status_code == 200
        r = client.get(f"/api/users/{uid}/saved")
        assert r.status_code == 200
        assert any(p["id"] == "prod_11" for p in r.json())

        # 7. Smart Matchmaker NLP search: "College essentials under ₹1,500"
        r = client.post(
            "/api/search/smart",
            json={"user_id": uid, "query": "College essentials under ₹1,500", "limit": 10},
        )
        assert r.status_code == 200
        data = r.json()
        assert data["intent"]["max_budget"] == 1500.0
        assert "college" in data["intent"]["detected_occasions"]
        assert len(data["products"]) > 0
        assert all(p["price"] <= 1500.0 for p in data["products"])

        # 8. Real Evaluation Metrics
        r = client.get("/api/evaluation?k=5")
        assert r.status_code == 200
        ev = r.json()
        assert ev["hybrid"]["evaluated_users"] > 0
        assert 0.0 <= ev["hybrid"]["precision_at_5"] <= 1.0
        assert 0.0 <= ev["hybrid"]["recall_at_5"] <= 1.0
        assert 0.0 < ev["hybrid"]["catalog_coverage"] <= 1.0
