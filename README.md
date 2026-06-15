# OECD Finance Pipeline

ETL de dados públicos da [OCDE](https://data-explorer.oecd.org/) (finanças públicas / COFOG) para SQLite — projeto de portfólio com extração via API SDMX, transformação em pandas, carga idempotente, observabilidade, dead-letter queue (DLQ) e retry na extração.

## O que faz

1. **Extract** — baixa CSV da OECD Data Explorer (`format=csvfilewithlabels`), grava em `data/raw/` com timestamp UTC.
2. **Transform** — lê o CSV mais recente, filtra linhas `DATAFLOW`, normaliza colunas (`TIME_PERIOD`, `OBS_VALUE`, dimensões COFOG) e valida o resultado.
3. **Load** — substitui fatos na tabela SQLite (`facts`) de forma idempotente (DELETE + INSERT por execução).

```mermaid
flowchart LR
  API[OECD API] -->|HTTP + retry| RAW[data/raw/*.csv]
  RAW --> TRANS[transform.py]
  TRANS -->|OK| DB[(SQLite)]
  TRANS -->|erro| DLQ[data/quarantine/]
```

## Estrutura

```
OECD Finance Project/
├── src/oecd_finance/
│   ├── config.py       # Settings (pydantic-settings, prefixo OECD_)
│   ├── extract.py      # fetch CSV, retry, save raw
│   ├── transform.py    # normalize + quarantine em falha
│   ├── store.py        # init_db, load_facts
│   ├── load.py         # orquestra transform + store
│   ├── quarantine.py   # DLQ (move + .reason.txt)
│   ├── log_config.py   # logging formatado
│   └── cli.py          # oecd-pipeline
├── data/
│   ├── raw/            # CSV baixados (gitignored)
│   ├── processed/      # reservado
│   └── quarantine/     # CSV inválidos (gitignored)
├── tests/
│   └── fixtures/       # sample_oecd.csv
├── docs/devlog.md      # histórico de desenvolvimento
├── pyproject.toml
├── Makefile.ps1
└── .env.example
```

## Setup

```powershell
cd "OECD Finance Project"
copy .env.example .env
# Cole a URL da API no .env (ver abaixo)
pip install -e ".[dev]"
```

### URL da API

No [OECD Data Explorer](https://data-explorer.oecd.org/), monte o dataset desejado (ex.: Government Finances, COFOG, EUA, 2020–2024), abra **Developer API** e copie a URL. O pipeline adiciona `format=csvfilewithlabels` se ainda não estiver presente.

Exemplo de variáveis em `.env`:

| Variável | Descrição | Padrão |
|----------|-----------|--------|
| `OECD_API_URL` | URL completa da API SDMX | *(obrigatório)* |
| `OECD_DATABASE_PATH` | Caminho do SQLite | `data/oecd_finance.db` |
| `OECD_RAW_DIR` | Pasta de CSV brutos | `data/raw` |
| `OECD_QUARANTINE_DIR` | Pasta DLQ | `data/quarantine` |
| `OECD_REQUEST_TIMEOUT_SECONDS` | Timeout HTTP | `120` |
| `OECD_EXTRACT_MAX_ATTEMPTS` | Tentativas na extração | `4` |
| `OECD_EXTRACT_RETRY_BACKOFF_SECONDS` | Espera entre tentativas | `2` |

## Uso

```powershell
.\Makefile.ps1 help
.\Makefile.ps1 extract      # só download
.\Makefile.ps1 load          # transform + SQLite
.\Makefile.ps1 pipeline     # extract + load
.\Makefile.ps1 test         # pytest

# ou diretamente:
oecd-pipeline --extract
oecd-pipeline --load
oecd-pipeline --dry-run     # transform sem gravar no DB
```

Logs incluem timestamp, módulo e duração (`elapsed_seconds`) em cada etapa. Falhas terminam com `exit code 1` e mensagem explícita no stderr.

## Testes

11 testes unitários cobrem formatação de URL, fetch com mock, normalização, carga SQLite, DLQ e retry:

```powershell
pytest tests -v
```

## Recursos implementados

- **Retry na extração** — até N tentativas com backoff configurável; warnings entre tentativas.
- **DLQ (quarantine)** — CSV que falha na transformação é movido para `data/quarantine/` com arquivo `.reason.txt`.
- **Observabilidade** — logging estruturado (INFO/WARNING/ERROR) sem prints duplicados na CLI.
- **Idempotência na carga** — `load_facts` limpa e reinsere; reexecutar o pipeline não duplica linhas.

## Roadmap

- [ ] API read-only (FastAPI) sobre SQLite — `/health`, consultas agregadas
- [ ] Export parquet em `data/processed/`
- [ ] CI (GitHub Actions) com pytest

## Licença

MIT — ver [LICENSE](LICENSE).
