# Devlog — OECD Finance Pipeline

Registro do desenvolvimento passo a passo (modo aprendizado). FastAPI adiado para uma fase posterior.

## Fase 1 — Esqueleto e configuração

- Monorepo Python com `src/oecd_finance/`, `pyproject.toml`, entry point `oecd-pipeline`.
- `config.py` com `pydantic-settings` e prefixo `OECD_` (URL, paths, timeout).
- `Makefile.ps1` para `install`, `extract`, `load`, `pipeline`, `test`.
- `.env.example` documentando variáveis; `.env` local gitignored.

## Fase 2 — Extract

- `ensure_csv_format` — garante `format=csvfilewithlabels` na URL SDMX.
- `fetch_csv` — GET com `requests`, timeout configurável.
- `save_raw_csv` — grava bytes (evita `\r\r\n` do `write_text` no Windows).
- `run_extract` — orquestra download + save com logs e `elapsed_seconds`.

## Fase 3 — Transform e Load

- `latest_raw_csv` — seleciona o CSV mais recente em `data/raw/`.
- `read_raw_csv` — lê CSV; filtra linhas onde a primeira coluna é `DATAFLOW`.
- `normalize_facts` — renomeia colunas label para schema fixo (`TIME_PERIOD`, `OBS_VALUE`, etc.).
- `store.py` — `init_db`, tabela `facts`, `load_facts` (DELETE + `to_sql`).
- `run_load` — transform → store; `--dry-run` pula escrita no DB.

## Fase 4 — Observabilidade

- `log_config.py` — formato `[LEVEL] module: message`.
- CLI sem `print`; erros via `logger.error` + `SystemExit(1)`.
- Cada `run_*` registra início, fim e duração.

## Fase 5 — DLQ (quarantine)

- `quarantine.py` — `move_to_quarantine` com `shutil.move` + `.reason.txt`.
- `run_transform` envia CSV inválido para `data/quarantine/` e levanta `TransformError`.
- Config `OECD_QUARANTINE_DIR`; pasta gitignored exceto `.gitkeep`.

## Fase 6 — Retry na extração

- `OECD_EXTRACT_MAX_ATTEMPTS` (padrão 4) e `OECD_EXTRACT_RETRY_BACKOFF_SECONDS` (padrão 2).
- Loop em `fetch_csv` com `logger.warning` entre tentativas.
- Testes mock: sucesso na 3ª tentativa; falha após esgotar max.

## Fase 7 — Testes

Fixture `tests/fixtures/sample_oecd.csv` (header + 3 linhas DATAFLOW).

| Teste | Cobertura |
|-------|-----------|
| `ensure_csv_format` | URL com/sem parâmetro format |
| `fetch_csv` | sucesso HTTP / erro HTTP |
| `fetch_csv` retry | sucesso tardio / esgotamento |
| `read_raw_csv` | fixture local |
| `normalize_facts` | colunas limpas |
| `load_facts` | SQLite em tmp_path |
| `move_to_quarantine` | move + reason file |
| `run_transform` quarantine | CSV inválido → DLQ |

**Estado:** 11 passed (`pytest tests -v`).

## Próximo passo (pausado)

- FastAPI read-only: `queries.py`, `/health`, endpoints de consulta sobre `facts`.
- CI com GitHub Actions.
- Polimento: typo em log de extract (`exmpty` → `empty`).

## Comandos úteis

```powershell
.\Makefile.ps1 pipeline
.\Makefile.ps1 test
oecd-pipeline --help
```
