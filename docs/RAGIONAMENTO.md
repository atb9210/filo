# Dal problema alla soluzione

## 1. Il problema
Diverse sessioni di Claude Code aperte su progetti diversi. Riprendere significa o continuare una conversazione enorme, o fare `/clear` e rispiegare tutto.

## 2. Guardare dentro
La trascrizione (`~/.claude/projects/<cartella>/<sessione>.jsonl`) contiene messaggi, chiamate ai tool, risultati e la forma della richiesta inviata al modello. Sommando i pezzi si vede cosa pesa.

In una sessione reale da 188k: definizioni dei tool 18k, risultati dei tool 15k, elenchi di skill e MCP 12k, risposte 5k, messaggi dell'utente meno di 1k. Resta un 60% non misurabile: ragionamento salvato cifrato ed errore della stima (4 caratteri = 1 token).

## 3. L'intuizione
Messaggi e risposte sono piccoli (in quella sessione circa 5k su 188k) e dicono cosa si stava facendo. File letti e output si rileggono quando servono. Quindi dopo `/clear` basta ricaricare la conversazione: nessun riassunto da generare.

Primo test: ripresa riuscita senza spiegare nulla. La conversazione intera valeva circa 3.600 token.

## 4. La cache cambia i conti
Il contesto in cache non è gratis: si rilegge a ogni chiamata, a circa un decimo del prezzo. Con i prezzi API (cache da 1 ora), in token equivalenti:

| Chiamate che restano | Continuare con 250k | `/clear`, poi 50k |
|---|---|---|
| 3 | 75k | 115k |
| 5 | 125k | 125k |
| 20 | 500k | 200k |
| 50 | 1.250k | 350k |

La durata della cache non si indovina: l'API la indica in `usage.cache_creation`. La scadenza è l'ultima risposta più quella durata, ed è una stima.

## 5. Dal numero al verdetto
La prima riga di stato diceva `/clear se >21 chiamate`: corretta e inutile, perché nessuno sa quante chiamate mancano. È diventata un verdetto a soglie (100k e 250k, scelte a occhio).

## 6. Alternative
| Strada | Quando |
|---|---|
| `/clear` + `/riprendi` | Cambio di lavoro, o per riavere le parole esatte senza riassunto |
| Compattazione automatica (`autoCompactWindow`) | Se non si vuole digitare nulla; genera un riassunto, quindi costa di più |
| Idle compaction (`idleCompaction`) | Pause lunghe; non provata in questo progetto |

Un comando personale non può lanciare `/clear`. Si può solo agganciare la ripresa a un hook `SessionStart` (non fatto).

## 7. Cosa resta aperto
- Misurare il consumo reale in abbonamento: stesso lavoro in una sessione grande e in una pulita.
- `/riprendi` tiene la parte finale (circa 7k token): nei lavori lunghi si perde l'obiettivo iniziale. Andrebbero aggiunti sempre i primi messaggi.
- Con due sessioni nella stessa cartella può riprendere quella sbagliata (l'intestazione mostra quale).
- L'elenco dei file modificati non vede quelli scritti da comandi Bash.
