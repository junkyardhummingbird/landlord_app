from datetime import date


def seed_tenant(client):
    payload = {
        "name": "Payer One",
        "rent_amount": 3000.0,
        "due_date": date.today().strftime("%Y-%m-%d"),
    }
    resp = client.post("/tenants", json=payload)
    assert resp.status_code == 201
    listing = client.get("/tenants").get_json()
    return next(t for t in listing if t["name"] == "Payer One")["tenant_id"]


def test_add_and_get_payments(client, app_ctx):
    tenant_id = seed_tenant(client)

    pay = {
        "tenant_id": tenant_id,
        "month": "Oct-2025",
        "amount_paid": 3000.0,
        "date_paid": date.today().strftime("%Y-%m-%d"),
    }
    resp = client.post("/payments", json=pay)
    assert resp.status_code == 201

    resp = client.get("/payments")
    assert resp.status_code == 200
    body = resp.get_json()
    assert any(p["tenant_id"] == tenant_id for p in body)


def test_update_and_delete_payment(client, app_ctx):
    tenant_id = seed_tenant(client)
    pay = {
        "tenant_id": tenant_id,
        "amount_paid": 1000.0,
        "date_paid": date.today().strftime("%Y-%m-%d"),
    }
    created = client.post("/payments", json=pay)
    assert created.status_code == 201

    allp = client.get("/payments").get_json()
    payment_id = allp[-1]["payment_id"]

    upd = client.put(f"/payments/{payment_id}", json={"amount_paid": 1500.0})
    assert upd.status_code == 200

    # delete
    dele = client.delete(f"/payments/{payment_id}")
    assert dele.status_code == 200


