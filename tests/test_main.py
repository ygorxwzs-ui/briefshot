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


def test_whitespace_only_tema_is_rejected():
    r = client.post("/api/prompt", json={"tema": "   "})
    assert r.status_code == 422


def test_empty_optional_fields_count_as_missing():
    r = client.post("/api/prompt", json={
        "tema": "foto de caneca artesanal legal",
        "sujeito": "",
        "acao": "   ",
    })
    assert r.status_code == 200
    assert r.json()["completeness_percent"] == 0
    assert set(r.json()["filled_defaults"]) == {"sujeito", "acao", "ambiente", "camera", "luz"}


def test_unknown_field_is_rejected():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal", "sugeito": "typo"})
    assert r.status_code == 422


def test_newlines_are_collapsed_in_prompt():
    r = client.post("/api/prompt", json={
        "tema": "retrato editorial",
        "sujeito": "mulher\nde vermelho\r\nsaltos altos",
    })
    assert r.status_code == 200
    assert "\n" not in r.json()["prompt_text"]
    assert "mulher de vermelho saltos altos" in r.json()["prompt_text"]


def test_negative_default_without_proibido():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal"})
    assert r.json()["negative_prompt"] == "sem texto, sem marca d'água, sem rostos deformados, sem dedos extras"


def test_idioma_pt_connectors_and_negative():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal", "idioma": "pt"})
    body = r.json()
    assert body["idioma"] == "pt"
    assert ", em " in body["prompt_text"] and "iluminado por" in body["prompt_text"]
    assert body["negative_prompt"].startswith("sem texto")


def test_idioma_en_connectors_and_negative():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal", "idioma": "en"})
    body = r.json()
    assert body["idioma"] == "en"
    assert ", in " in body["prompt_text"] and "lit by" in body["prompt_text"]
    assert body["negative_prompt"].startswith("no text")


def test_idioma_uppercase_is_normalized():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal", "idioma": "EN"})
    assert r.status_code == 200
    assert r.json()["idioma"] == "en"


def test_idioma_invalid_is_rejected():
    r = client.post("/api/prompt", json={"tema": "foto de caneca legal", "idioma": "fr"})
    assert r.status_code == 422


def test_oversized_body_returns_413():
    r = client.post("/api/prompt", content=b"x" * 20000,
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 413


def test_examples_endpoint_returns_three_usable_briefings():
    r = client.get("/api/examples")
    assert r.status_code == 200
    examples = r.json()
    assert len(examples) == 3
    allowed = {"tema", "sujeito", "acao", "ambiente", "camera", "luz", "proibido"}
    for ex in examples:
        assert ex.keys() <= allowed
        assert ex["tema"]
        # cada exemplo é um BriefingIn válido aceito pelo POST
        posted = client.post("/api/prompt", json=ex)
        assert posted.status_code == 200


def test_cors_preflight_allows_any_origin():
    r = client.options("/api/prompt", headers={
        "Origin": "https://exemplo.com",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert r.status_code == 200
    assert r.headers.get("access-control-allow-origin") == "*"
