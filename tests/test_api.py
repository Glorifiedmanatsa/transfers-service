import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

# Sample data: customer 1 owns recipients 1 and 2; customer 2 owns recipient 3.


def create(customer_id=1, recipient_id=1, amount=100):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_create_transfer_calculates_fee_and_total():
    r = create(amount=100)
    assert r.status_code == 201
    body = r.json()
    assert body["fee"] == 3.0
    assert body["total"] == 103.0
    assert body["status"] == "PENDING"


@pytest.mark.parametrize("amount, fee", [(10, 2.0), (1000, 30.0)])
def test_boundary_amounts_are_accepted(amount, fee):
    r = create(amount=amount)
    assert r.status_code == 201
    assert r.json()["fee"] == fee


@pytest.mark.parametrize("amount", [5, 9.99, 1000.01, 0, "abc", 100.123])
def test_invalid_amounts_are_rejected(amount):
    r = create(amount=amount)
    assert r.status_code == 400


def test_recipient_of_another_customer_is_rejected():
    r = create(customer_id=1, recipient_id=3)
    assert r.status_code == 400


def test_unknown_customer_is_rejected():
    r = create(customer_id=99999, recipient_id=1)
    assert r.status_code == 400


def test_get_missing_transfer_returns_404():
    assert client.get("/transfers/99999999").status_code == 404


def test_get_existing_transfer():
    created = create().json()
    r = client.get(f"/transfers/{created['id']}")
    assert r.status_code == 200
    assert r.json()["id"] == created["id"]


def test_cancel_flow():
    created = create().json()
    r = client.patch(f"/transfers/{created['id']}/cancel")
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELLED"

    # Cancelling again must fail: it is no longer PENDING.
    assert client.patch(f"/transfers/{created['id']}/cancel").status_code == 409
    # Unknown transfer.
    assert client.patch("/transfers/99999999/cancel").status_code == 404


def test_list_is_newest_first_and_status_filter_works():
    first = create().json()
    second = create().json()

    r = client.get("/customers/1/transfers")
    assert r.status_code == 200
    ids = [t["id"] for t in r.json()]
    assert ids.index(second["id"]) < ids.index(first["id"])

    client.patch(f"/transfers/{first['id']}/cancel")
    r = client.get("/customers/1/transfers?status=CANCELLED")
    assert r.status_code == 200
    assert all(t["status"] == "CANCELLED" for t in r.json())
    assert first["id"] in [t["id"] for t in r.json()]


def test_bad_status_filter_is_rejected():
    assert client.get("/customers/1/transfers?status=NOPE").status_code == 400


def test_list_for_unknown_customer_returns_404():
    assert client.get("/customers/99999/transfers").status_code == 404
