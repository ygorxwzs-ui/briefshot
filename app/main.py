# -*- coding: utf-8 -*-
"""briefshot — API que transforma um briefing solto em prompt estruturado.

Motor determinístico (sem chave de API): os campos recebidos viram as camadas
SUJEITO / AÇÃO / AMBIENTE / CÂMERA / LUZ; o que faltar é preenchido com um
default profissional e reportado em `filled_defaults` — nunca falha em silêncio.
"""
from pathlib import Path
from typing import Annotated, Any, Literal

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

app = FastAPI(title="briefshot", description="Briefing -> prompt estruturado (sujeito, ação, ambiente, câmera, luz).")

STATIC = Path(__file__).parent / "static" / "index.html"
LAYERS = ["sujeito", "acao", "ambiente", "camera", "luz"]
MAX_BODY_BYTES = 16_384

DEFAULTS = {
    "sujeito": None,  # derivado do tema
    "acao": "performs one clear main action, in a single continuous gesture",
    "ambiente": "a realistic environment with texture, depth and atmosphere",
    "camera": "medium shot, 85mm lens, slow dolly-in ending on the subject",
    "luz": "soft natural light from a named source, with a clear time of day",
}


class BodyLimitMiddleware:
    """Rejeita corpo > MAX_BODY_BYTES antes do parse (413), sem ler o stream."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            for name, value in scope.get("headers", []):
                if name == b"content-length" and int(value) > MAX_BODY_BYTES:
                    resp = JSONResponse({"detail": "Corpo maior que o limite (16 KB)."}, status_code=413)
                    await resp(scope, receive, send)
                    return
        await self.app(scope, receive, send)


app.add_middleware(BodyLimitMiddleware)
# API pública sem credenciais: qualquer origem pode chamar (a demo é same-origin).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

CleanStr = Annotated[str, StringConstraints(min_length=3, max_length=300)]


def _normalizar(v: Any) -> Any:
    """Colapsa whitespace interno (inclusive \\n) e devolve None p/ string vazia."""
    if isinstance(v, str):
        collapsed = " ".join(v.split())
        return collapsed or None
    return v


class BriefingIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tema: CleanStr = Field(..., examples=["anúncio de um perfume artesanal para mulheres de 30 anos"])
    idioma: Literal["pt", "en"] = Field(default="pt", examples=["en"])
    sujeito: CleanStr | None = Field(default=None, examples=["woman in her early 30s, dark hair in a low bun, cream silk blouse"])
    acao: CleanStr | None = Field(default=None, examples=["raises a small amber glass perfume bottle to her neck"])
    ambiente: CleanStr | None = Field(default=None, examples=["minimalist bathroom in warm beige tones"])
    camera: CleanStr | None = Field(default=None, examples=["close-up, 85mm lens, slow dolly-in ending on her profile"])
    luz: CleanStr | None = Field(default=None, examples=["soft morning window light from camera-left"])
    proibido: CleanStr | None = Field(default=None, examples=["texto na tela, marcas, rostos deformados"])

    @model_validator(mode="before")
    @classmethod
    def _limpar(cls, data: Any) -> Any:
        if isinstance(data, dict):
            out = {}
            for k, v in data.items():
                v = _normalizar(v)
                out[k] = v.lower() if k == "idioma" and isinstance(v, str) else v
            return out
        return data


class PromptOut(BaseModel):
    idioma: str
    layers: dict[str, str]
    prompt_text: str
    completeness_percent: int
    filled_defaults: list[str]
    negative_prompt: str


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC)


EXAMPLES: list[dict[str, str]] = [
    {
        "tema": "anúncio de perfume artesanal para mulheres de 30 anos",
        "sujeito": "woman in her early 30s, dark hair in a low bun, cream silk blouse",
        "acao": "raises a small amber glass perfume bottle to her neck",
        "ambiente": "minimalist bathroom in warm beige tones",
        "camera": "close-up, 85mm lens, slow dolly-in ending on her profile",
        "luz": "soft morning window light from camera-left",
        "proibido": "texto na tela, marcas",
    },
    {
        "tema": "foto de produto: caneca de cerâmica artesanal",
        "sujeito": "caneca de cerâmica fosca verde-sálvia, rachadura fina na borda",
        "ambiente": "sobre linho cru em mesa de carvalho desgastado",
        "luz": "luz de janela lateral às 9h da manhã",
        "proibido": "texto na imagem, mãos",
    },
    {
        "tema": "retrato editorial de chef em cozinha de restaurante",
        "sujeito": "chef de 55 anos, farinha nas mãos, avental escuro",
        "acao": "sova uma massa em câmera lenta",
        "camera": "retrato 85mm, fundo desfocado, câmera estável",
        "luz": "janela lateral única, luz do fim da tarde",
    },
]


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "briefshot"}


@app.get("/api/examples", response_model=list[dict[str, str]])
def examples() -> list[dict[str, str]]:
    return EXAMPLES


@app.post("/api/prompt", response_model=PromptOut)
def make_prompt(brief: BriefingIn) -> PromptOut:
    provided = {k: getattr(brief, k) for k in LAYERS if getattr(brief, k)}
    defaults = dict(DEFAULTS)
    en = brief.idioma == "en"
    defaults["sujeito"] = (
        f"{brief.tema}, with specific visual detail" if en
        else f"{brief.tema}, com detalhe visual específico"
    )
    layers = {k: provided.get(k) or defaults[k] for k in LAYERS}
    filled = [k for k in LAYERS if k not in provided]

    if en:
        prompt_text = (
            f"{layers['sujeito']}, {layers['acao']}, in {layers['ambiente']}, "
            f"{layers['camera']}, lit by {layers['luz']}, photorealistic, high detail"
        )
        negative = "no text, no watermark, no deformed faces, no extra fingers"
    else:
        prompt_text = (
            f"{layers['sujeito']}, {layers['acao']}, em {layers['ambiente']}, "
            f"{layers['camera']}, iluminado por {layers['luz']}, fotorrealista, alto detalhe"
        )
        negative = "sem texto, sem marca d'água, sem rostos deformados, sem dedos extras"
    if brief.proibido:
        negative += f", {brief.proibido}"

    return PromptOut(
        idioma=brief.idioma,
        layers=layers,
        prompt_text=prompt_text,
        completeness_percent=round(len(provided) / len(LAYERS) * 100),
        filled_defaults=filled,
        negative_prompt=negative,
    )
