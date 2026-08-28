"""
Tests for the plain CRUD parts of the Leads API (app/api/leads.py).

No LLM involved here on purpose - create/list/get a lead is normal
database work, so these tests run instantly and don't need any API
key or network access.
"""


def test_create_lead_returns_the_lead_with_defaults(client):
    response = client.post(
        "/api/leads",
        json={
            "company_name": "Test Corp",
            "industry": "Manufacturing",
            "location": "Mumbai",
            "requirement": "Need 100 office chairs",
            "budget": 100000,
            "quantity": 100,
        },
    )

    assert response.status_code == 201
    data = response.json()
    assert data["company_name"] == "Test Corp"
    assert data["status"] == "NEW"
    assert data["lead_score"] is None  # not analyzed yet
    assert data["priority"] is None


def test_create_lead_rejects_missing_required_fields(client):
    response = client.post("/api/leads", json={"company_name": "Missing Fields Corp"})
    assert response.status_code == 422  # Pydantic validation error


def test_get_lead_by_id(client):
    created = client.post(
        "/api/leads",
        json={
            "company_name": "Lookup Corp",
            "industry": "Retail",
            "location": "Delhi",
            "requirement": "Need printers",
        },
    ).json()

    response = client.get(f"/api/leads/{created['id']}")
    assert response.status_code == 200
    assert response.json()["company_name"] == "Lookup Corp"


def test_get_nonexistent_lead_returns_404(client):
    response = client.get("/api/leads/999999")
    assert response.status_code == 404


def test_list_leads_returns_created_lead(client):
    client.post(
        "/api/leads",
        json={
            "company_name": "List Test Corp",
            "industry": "Healthcare",
            "location": "Pune",
            "requirement": "Need networking equipment",
        },
    )

    response = client.get("/api/leads")
    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["company_name"] == "List Test Corp"


def test_list_leads_filters_by_location(client):
    client.post("/api/leads", json={
        "company_name": "Mumbai Corp", "industry": "Retail", "location": "Mumbai", "requirement": "Chairs",
    })
    client.post("/api/leads", json={
        "company_name": "Delhi Corp", "industry": "Retail", "location": "Delhi", "requirement": "Chairs",
    })

    response = client.get("/api/leads", params={"location": "Mumbai"})
    data = response.json()
    assert data["total"] == 1
    assert data["items"][0]["company_name"] == "Mumbai Corp"


def test_list_leads_search_matches_company_name(client):
    client.post("/api/leads", json={
        "company_name": "Unique Search Target Ltd", "industry": "Retail", "location": "Pune", "requirement": "Chairs",
    })

    response = client.get("/api/leads", params={"search": "Search Target"})
    data = response.json()
    assert data["total"] == 1
