# -*- coding: utf-8 -*-
"""briefshot — API que transforma um briefing solto em prompt estruturado.

Motor determinístico (sem chave de API): os campos recebidos viram as camadas
SUJEITO / AÇÃO / AMBIENTE / CÂMERA / LUZ; o que faltar é preenchido com um
default profissional e reportado em `filled_defaults` — nunca falha em silêncio.
"""
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, StringConstraints

app = FastAPI(title="briefshot", description="Briefing -> prompt estruturado (sujeito, ação, ambiente, câmera, luz).")

STATIC = Path(__file__).parent / "static" / "index.html"
LAYERS = ["sujeito", "acao", "ambiente", "camera", "luz"]

DEFAULTS = {
    "sujeito": None,  # derivado do tema
    "acao": "performs one clear main action, in a single continuous gesture",
    "ambiente": "a realistic environment with texture, depth and atmosphere",
    "camera": "medium shot, 85mm lens, slow dolly-in ending on the subject",
    "luz": "soft natural light from a named source, with a clear time of day",
}

CleanStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class BriefingIn(BaseModel):
    tema: CleanStr = Field(..., examples=["anúncio de um perfume artesanal para mulheres de 30 anos"])
    sujeito: CleanStr | None = Field(default=None, examples=["woman in her early 30s, dark hair in a low bun, cream silk blouse"])
    acao: CleanStr | None = Field(default=None, examples=["raises a small amber glass perfume bottle to her neck"])
    ambiente: CleanStr | None = Field(default=None, examples=["minimalist bathroom in warm beige tones"])
    camera: CleanStr | None = Field(default=None, examples=["close-up, 85mm lens, slow dolly-in ending on her profile"])
    luz: CleanStr | None = Field(default=None, examples=["soft morning window light from camera-left"])
    proibido: CleanStr | None = Field(default=None, examples=["texto na tela, marcas, rostos deformados"])


class PromptOut(BaseModel):
    layers: dict[str, str]
    prompt_text: str
    completeness_percent: int
    filled_defaults: list[str]
    negative_prompt: str


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "briefshot"}


@app.post("/api/prompt", response_model=PromptOut)
def make_prompt(brief: BriefingIn) -> PromptOut:
    provided = {k: getattr(brief, k) for k in LAYERS if getattr(brief, k)}
    defaults = dict(DEFAULTS)
    defaults["sujeito"] = f"{brief.tema}, with specific visual detail"
    layers = {k: provided.get(k) or defaults[k] for k in LAYERS}
    filled = [k for k in LAYERS if k not in provided]

    prompt_text = (
        f"{layers['sujeito']}, {layers['acao']}, in {layers['ambiente']}, "
        f"{layers['camera']}, lit by {layers['luz']}, photorealistic, high detail"
    )
    negative = "no text, no watermark, no deformed faces, no extra fingers"
    if brief.proibido:
        negative += f", {brief.proibido}"

    return PromptOut(
        layers=layers,
        prompt_text=prompt_text,
        completeness_percent=round(len(provided) / len(LAYERS) * 100),
        filled_defaults=filled,
        negative_prompt=negative,
    )
