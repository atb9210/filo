# Architettura e dati

```mermaid
flowchart LR
  T[(Trascrizioni .jsonl)] --> S[sessioni.py] --> J[JSON] --> W[Pagine web]
  T --> R[riprendi.py] --> C[comando /riprendi]
  T --> V[consiglio.py] --> L[status line]
  M[(Note .md)] --> G[genera.py] --> H[grafo HTML]
```

Tutto in sola lettura, nessun database, nessuna chiamata a modelli. Sul server lo stesso `sessioni.py` si esegue via SSH (`ssh <server> python3 - < sessioni.py`), senza installare nulla.

## Campi usati della trascrizione

| Campo | A cosa serve |
|---|---|
| `message.usage` | Contesto reale: input + lettura cache + scrittura cache |
| `usage.cache_creation` | Durata della cache (5 minuti o 1 ora) |
| `api-request-shape` | Prompt di sistema e definizioni dei tool |
| `attachment` | CLAUDE.md, elenchi di skill, hook |
| `compact_boundary`, `isCompactSummary` | Riparte il conteggio dopo una compattazione |
| `customTitle`, `aiTitle` | Nome della sessione |

## Privacy
Le trascrizioni possono contenere dati di clienti e chiavi incollate in chat: l'interfaccia gira solo in locale, protetta da accesso, e non va pubblicata.
