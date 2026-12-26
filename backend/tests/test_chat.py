STAFF = {"X-Staff-Key": "test-key"}


def make_link(client, delivered=True, ref="T-1"):
    customer = client.post("/api/customers", headers=STAFF, json={
        "full_name": "Test Person", "phone_number": "+9477000000" + ref[-1], "email": f"{ref}@example.com",
        "language": "English", "country": "Sri Lanka"}).json()
    order = client.post("/api/orders", headers=STAFF, json={
        "order_reference": ref, "customer_id": customer["id"], "total_amount": 10,
        "items": [{"medicine_name": "Vitamin D", "quantity": 1}]}).json()
    if delivered:
        client.patch(f"/api/orders/{order['id']}/status", headers=STAFF, json={"delivery_status": "DELIVERED"})
    response = client.post(f"/api/chat/links/{order['id']}", headers=STAFF)
    return order, response


def say(client, token, text):
    return client.post(f"/api/chat/t/{token}/messages", json={"text": text}).json()["messages"][-1]["text"]


def queue(client, **params):
    return client.get("/api/analysis/handoff-cases", headers=STAFF, params=params).json()


def test_staff_routes_need_the_key(client):
    assert client.get("/api/customers").status_code == 401
    assert client.get("/api/analysis", headers={"X-Staff-Key": "wrong"}).status_code == 401
    assert client.post("/api/calls/gather-result/x").status_code == 401


def test_link_only_for_delivered_orders(client):
    assert make_link(client, delivered=False)[1].status_code == 400


def test_chat_escalates_and_never_downgrades(client):
    order, response = make_link(client)
    token = response.json()["url"].rsplit("/", 1)[1]
    view = client.get(f"/api/chat/t/{token}").json()
    assert set(view) == {"pharmacy", "order_reference", "delivered_at", "items", "messages"}
    assert "What would you like to ask" in say(client, token, "I have a question")

    assert "Did your order arrive" in say(client, token, "hi")
    assert queue(client) == []

    say(client, token, "One strip is missing")
    [case] = queue(client, unnotified_only=True)
    client.post(f"/api/analysis/{case['id']}/mark-notified", headers=STAFF)
    assert queue(client, unnotified_only=True) == []

    assert "medical advice" in say(client, token, "Also I have a headache")
    [case] = queue(client, unnotified_only=True)  # more serious, so staff are alerted again
    assert case["pharmacist_required"] and case["priority"] == "critical"

    say(client, token, "Otherwise all good")
    say(client, token, "no thanks")
    [case] = queue(client)
    assert case["issue_type"] == "pharmacist_support" and case["handoff_required"]
    saved = client.get(f"/api/orders/{order['id']}", headers=STAFF).json()
    assert saved["call_status"] == "HANDOFF_REQUIRED"


def test_happy_path_and_same_link_reused(client):
    order, response = make_link(client)
    url = response.json()["url"]
    assert client.post(f"/api/chat/links/{order['id']}", headers=STAFF).json()["url"] == url
    assert "glad" in say(client, url.rsplit("/", 1)[1], "Yes, all good")
    assert queue(client) == []


def test_unknown_link_and_long_message(client):
    assert client.get("/api/chat/t/nope").status_code == 404
    token = make_link(client)[1].json()["url"].rsplit("/", 1)[1]
    assert client.post(f"/api/chat/t/{token}/messages", json={"text": "x" * 501}).status_code == 422


def test_resolved_case_leaves_queue_until_something_new(client):
    token = make_link(client)[1].json()["url"].rsplit("/", 1)[1]
    say(client, token, "One strip is missing")
    [case] = queue(client)
    assert client.post(f"/api/analysis/{case['id']}/resolve", headers=STAFF).status_code == 204
    assert queue(client) == []
    say(client, token, "no thanks")
    assert queue(client) == []
    say(client, token, "The box was also damaged")
    assert len(queue(client, unnotified_only=True)) == 1
    client.post(f"/api/analysis/{case['id']}/resolve", headers=STAFF)
    assert client.delete(f"/api/analysis/{case['id']}/resolve", headers=STAFF).status_code == 204
    assert len(queue(client)) == 1


def test_model_words_reply_but_never_for_health(client, monkeypatch):
    from app.services import ai_analysis_service as ai

    answer = ["Which item is missing from your parcel?"]

    def fake(prompt, system=ai.ANALYSIS_SYSTEM_PROMPT, as_json=True):
        if as_json:
            raise RuntimeError("use the rules to sort")
        return answer[0]

    monkeypatch.setattr(ai.settings, "gemini_api_key", "fake")
    monkeypatch.setattr(ai.settings, "openai_api_key", "")
    monkeypatch.setattr(ai, "_ask_gemini", fake)
    token = make_link(client)[1].json()["url"].rsplit("/", 1)[1]
    assert answer[0] in say(client, token, "One strip is missing")
    assert "pharmacist" in say(client, token, "I have a headache after taking it")
    other = make_link(client, ref="T-2")[1].json()["url"].rsplit("/", 1)[1]
    answer[0] = "I have asked our pharmacist to follow up."
    assert "can't give medical advice" in say(client, other, "what is this one for?")
    assert any(c["order_reference"] == "T-2" and c["pharmacist_required"] for c in queue(client))
    answer[0] = "You can take two more, and we will refund you."
    assert "two more" not in say(client, token, "The box was damaged")


def test_staff_can_reply_and_the_assistant_steps_back(client):
    token = make_link(client)[1].json()["url"].rsplit("/", 1)[1]
    say(client, token, "One strip is missing")
    [case] = queue(client)
    sent = client.post(f"/api/analysis/{case['id']}/reply", headers=STAFF, json={"text": "Sending it today."})
    assert sent.status_code == 200
    assert client.get(f"/api/chat/t/{token}").json()["messages"][-1]["from"] == "staff"
    assert queue(client)[0]["staff_replied"]

    def last():
        return client.get(f"/api/chat/t/{token}").json()["messages"][-1]

    say(client, token, "thanks")
    assert last() == {**last(), "from": "customer", "text": "thanks"}
    assert not queue(client)[0]["staff_replied"]
    assert "1990" in say(client, token, "I feel dizzy")
    assert client.post(f"/api/analysis/{case['id']}/reply", json={"text": "x"}).status_code == 401
