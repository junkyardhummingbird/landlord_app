from datetime import date


def test_create_and_get_tenant(client, app_ctx):
    payload = {
        "name": "John Doe",
        "phone": "+260700000000",
        "email": "john@example.com",
        "rent_amount": 3500.00,
        "due_date": date.today().strftime("%Y-%m-%d"),
    }

    resp = client.post("/tenants", json=payload)
    assert resp.status_code == 201

    resp = client.get("/tenants")
    assert resp.status_code == 200
    data = resp.get_json()
    assert isinstance(data, list)
    assert any(t["name"] == "John Doe" for t in data)


def test_update_and_delete_tenant(client, app_ctx):
    # create
    payload = {
        "name": "Jane Roe",
        "rent_amount": 4000.0,
        "due_date": date.today().strftime("%Y-%m-%d"),
    }
    create = client.post("/tenants", json=payload)
    assert create.status_code == 201

    # find id
    listing = client.get("/tenants").get_json()
    tenant = next(t for t in listing if t["name"] == "Jane Roe")
    tenant_id = tenant["tenant_id"]

    # update
    upd = client.put(f"/tenants/{tenant_id}", json={"phone": "+260711111111"})
    assert upd.status_code == 200

    detail = client.get(f"/tenants/{tenant_id}").get_json()
    assert detail["phone"] == "+260711111111"

    # delete
    dele = client.delete(f"/tenants/{tenant_id}")
    assert dele.status_code == 200

    # ensure gone
    missing = client.get(f"/tenants/{tenant_id}")
    assert missing.status_code == 404


