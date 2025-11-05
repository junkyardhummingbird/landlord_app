from datetime import date, timedelta


def seed_tenant(client):
    payload = {
        "name": "Reminder User",
        "rent_amount": 3200.0,
        "due_date": (date.today() + timedelta(days=3)).strftime("%Y-%m-%d"),
    }
    resp = client.post("/tenants", json=payload)
    assert resp.status_code == 201
    listing = client.get("/tenants").get_json()
    return next(t for t in listing if t["name"] == "Reminder User")["tenant_id"]


def test_create_and_list_reminders(client, app_ctx):
    tenant_id = seed_tenant(client)

    # Manual create
    payload = {
        "tenant_id": tenant_id,
        "message": "Pay rent soon",
        "reminder_date": date.today().strftime("%Y-%m-%d"),
    }
    resp = client.post("/reminders", json=payload)
    assert resp.status_code == 200

    # list
    resp = client.get("/reminders")
    assert resp.status_code == 200
    data = resp.get_json()
    assert any(r["tenant"] for r in data)


def test_mark_reminder_sent(client, app_ctx):
    tenant_id = seed_tenant(client)

    # generate one reminder
    payload = {
        "tenant_id": tenant_id,
        "message": "Pay rent",
        "reminder_date": date.today().strftime("%Y-%m-%d"),
    }
    client.post("/reminders", json=payload)
    reminders = client.get("/reminders").get_json()
    reminder_id = reminders[-1]["id"]

    resp = client.put(f"/reminder/{reminder_id}/mark_sent")
    assert resp.status_code == 200


