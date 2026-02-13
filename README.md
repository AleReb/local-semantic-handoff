# local-semantic-handoff

Local-first Python utility for **OpenClaw** workflows.

It provides:
1) semantic search over `MEMORY.md` + `memory/*.md`
2) compact handoff summaries for model/session transitions

Designed to reduce context bloat while preserving continuity.

## Why this exists

Long tasks can fill context quickly, even if the visible chat is short. This tool separates:
- **Operational continuity** (short handoff)
- **Technical history** (stored in files, loaded only when needed)

## Features

- Local semantic index with FAISS
- Local embeddings via SentenceTransformers (no external API required)
- JSON search output with score/path/chunk
- Handoff template generator (`handoff/latest.md`)

## Installation

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
pip install -r requirements.txt
```

## Usage

### 1) Build index

```bash
python memory_local.py index --workspace "C:\Users\<username>\.openclaw\workspace"
```

### 2) Search memory

```bash
python memory_local.py search "cambio de modelo y compresión" --top-k 5
```

### 3) Generate handoff

```bash
python memory_local.py handoff \
  --objective "Cerrar tarea X y mover a nueva sesión" \
  --status "Implementación lista, pendiente validación" \
  --decisions "Usar flujo B: handoff + sesión nueva" \
  --next-step "Abrir sesión limpia y ejecutar validación final" \
  --tech-log "history/2026-02-13-task-x.md"
```

## Recommended workflow

1. Finish heavy task
2. Write technical log (`history/*.md`)
3. Generate handoff (`handoff/latest.md`)
4. Open clean session/model
5. Continue from handoff only

## OpenClaw Skill included

This repository includes a reusable OpenClaw skill:
- `skills/local-semantic-handoff/SKILL.md`

It standardizes the full flow:
- technical log
- handoff generation
- clean session/model continuation
- on-demand semantic lookup

## Project structure

```text
local-semantic-handoff/
├── memory_local.py
├── requirements.txt
├── DISCLAIMER.md
├── LICENSE
├── .gitignore
├── README.md
└── skills/
    └── local-semantic-handoff/
        └── SKILL.md
```

## Disclaimer

See [DISCLAIMER.md](DISCLAIMER.md).

## License

Creative Commons Attribution-NonCommercial 4.0 International (CC BY-NC 4.0).
See [LICENSE](LICENSE) and https://creativecommons.org/licenses/by-nc/4.0/
