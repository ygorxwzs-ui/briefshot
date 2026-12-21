# briefshot — briefing → prompt

**API viva:** você digita um briefing solto e recebe um prompt estruturado em 5 camadas
(SUJEITO · AÇÃO · AMBIENTE · CÂMERA · LUZ), com percentual de completude, lista do que foi
preenchido por padrão e negative prompt montado. Sem chave de LLM: motor determinístico.

```
tema ──► POST /api/prompt ──► { layers, prompt_text, completeness_percent,
                                filled_defaults, negative_prompt }
```

## Rodar (passo a passo)

**Antes de tudo:** você precisa do Python 3.10+ instalado e de um terminal aberto
**dentro desta pasta** (a pasta onde está este README).

### 1. Crie um ambiente isolado e instale as dependências

Isso cria uma pastinha `.venv` só pra este projeto (nada é instalado no Python do sistema)
e baixa o FastAPI, o Uvicorn e o pytest:

**Windows (PowerShell):**
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

> Se o PowerShell reclamar de script desabilitado, rode uma vez
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` e tente ativar de novo.

### 2. Suba o servidor

```bash
uvicorn app.main:app --reload
```

Deixe o terminal rodando (o `--reload` reinicia sozinho quando você edita um arquivo).
Você deve ver a linha `Uvicorn running on http://127.0.0.1:8000`. Pra parar: `Ctrl+C`.

### 3. Abra no navegador

- Demo: **http://localhost:8000** — digite um tema, clique em *Gerar prompt*.
- Swagger (testar os endpoints na mão): **http://localhost:8000/docs**

### Alternativa com Docker (opcional)

Se você usa Docker e não quer instalar Python:

```bash
docker build -t briefshot .
docker run -p 8000:8000 briefshot
```

Depois abra http://localhost:8000 do mesmo jeito. Pra encerrar, `Ctrl+C` no terminal.

## Testar

Com o servidor parado ou rodando (tanto faz), na mesma pasta e com a `.venv` ativa:

```bash
pytest
```

Você deve ver algo como `6 passed`. Se algum teste falhar, o pytest mostra o nome
do teste e o trecho esperado vs. recebido — é o ponto de partida pra corrigir.

## Exemplo (curl)

```bash
curl -X POST localhost:8000/api/prompt -H "Content-Type: application/json" -d '{
  "tema": "anúncio de perfume artesanal",
  "sujeito": "woman in her early 30s, cream silk blouse",
  "acao": "raises an amber glass bottle to her neck",
  "ambiente": "minimalist bathroom, warm beige tones",
  "camera": "close-up, 85mm, slow dolly-in ending on her profile",
  "luz": "soft morning window light from camera-left",
  "proibido": "text on screen"
}'
```

No Windows (PowerShell), o equivalente sem curl:

```powershell
Invoke-RestMethod -Uri http://localhost:8000/api/prompt -Method Post -ContentType "application/json" -Body '{"tema":"anúncio de perfume artesanal"}'
```

Resposta:

```json
{
  "layers": { "sujeito": "...", "acao": "...", "ambiente": "...", "camera": "...", "luz": "..." },
  "prompt_text": "woman in her early 30s, cream silk blouse, raises an amber glass bottle to her neck, in minimalist bathroom, warm beige tones, close-up, 85mm, slow dolly-in ending on her profile, lit by soft morning window light from camera-left, photorealistic, high detail",
  "completeness_percent": 100,
  "filled_defaults": [],
  "negative_prompt": "no text, no watermark, no deformed faces, no extra fingers, text on screen"
}
```

Se você enviar **só o tema**, as camadas faltantes são preenchidas com defaults
profissionais e listadas em `filled_defaults` (completude < 100%) — a API nunca
falha em silêncio: tema curto demais retorna `422`.

## Estrutura

```
app/main.py            # FastAPI: modelos Pydantic, endpoints, regras de camada
app/static/index.html  # demo (mesma origem, fetch -> /api/prompt)
tests/test_main.py     # saúde, página, completude total/parcial, defaults, 422
Dockerfile
```

## Escopo honesto

Sem banco de dados, sem autenticação, sem chamada a LLM. É uma prova de backend
Python (FastAPI/Pydantic/testes) + front-end interativo — não um produto fechado.

Feito por Ygor Barbosa · Brusque/SC · https://ygorfolio.vercel.app

## Apoio

Se este projeto te ajudou, uma star ajuda outras pessoas a encontrá-lo. Você também pode [pagar um café no Buy Me a Coffee](https://buymeacoffee.com/ygorxwzs0) ou [apoiar via GitHub Sponsors](https://github.com/sponsors/ygorxwzs-ui) — voluntário, nunca obrigatório. Minha [atividade de contribuições](https://github.com/ygorxwzs-ui?tab=overview#js-contribution-activity-description) está no perfil.
