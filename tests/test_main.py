from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_demo_page_served():
    r = client.get("/")
    assert r.status_code == 200
    assert "briefshot" in r.text.lower()
    assert "/api/prompt" in r.text  # rota textual sempre presente (sem depender do JS)


def test_full_briefing_is_complete():
    r = client.post("/api/prompt", json={
        "tema": "anúncio de perfume artesanal",
        "sujeito": "woman in her early 30s, cream silk blouse",
        "acao": "raises an amber glass bottle to her neck",
        "ambiente": "minimalist bathroom, warm beige tones",
        "camera": "close-up, 85mm, slow dolly-in on her profile",
        "luz": "soft morning window light from camera-left",
        "proibido": "text on screen",
    })
    assert r.status_code == 200
    body = r.json()
    assert body["completeness_percent"] == 100
    assert body["filled_defaults"] == []
    assert "amber glass bottle" in body["prompt_text"]
    assert "text on screen" in body["negative_prompt"]


def test_only_tema_fills_defaults_and_reports_them():
    r = client.post("/api/prompt", json={"tema": "foto de uma caneca de cerâmica artesanal"})
    assert r.status_code == 200
    body = r.json()
    assert body["completeness_percent"] == 0
    assert set(body["filled_defaults"]) == {"sujeito", "acao", "ambiente", "camera", "luz"}
    assert "caneca de cerâmica" in body["prompt_text"]


def test_partial_briefing_reports_partial_completeness():
    r = client.post("/api/prompt", json={
        "tema": "retrato de chef",
        "sujeito": "chef, 55 anos, farinha nas mãos",
        "luz": "janela lateral, luz do fim da tarde",
    })
    body = r.json()
    assert body["completeness_percent"] == 40
    assert body["filled_defaults"] == ["acao", "ambiente", "camera"]


def test_short_tema_is_rejected():
    r = client.post("/api/prompt", json={"tema": "ab"})
    assert r.status_code == 422
