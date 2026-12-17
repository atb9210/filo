![Filo: svuoti la sessione, non perdi il filo](docs/immagini/copertina.png)

# Filo

**Svuoti la sessione, non perdi il filo.**

**Strumenti per vedere cosa c'è nel contesto di una sessione di Claude Code, decidere quando svuotarlo e ripartire senza rispiegare il lavoro.**

| | |
|---|---|
| **Problema** | Più sessioni aperte, contesti da 200-600k token, nessuna idea di cosa li riempia. `/clear` alleggerisce ma fa perdere il filo |
| **Soluzione** | Una vista sul contenuto del contesto, un comando `/riprendi`, un verdetto sotto il prompt |
| **Stato** | In uso personale. Il risparmio sul piano in abbonamento **non è ancora misurato** |
| **Tecnologie** | Python 3 (solo libreria standard), TypeScript, Next.js per l'interfaccia (non inclusa) |

Questa repo è documentazione di un lavoro, **non un pacchetto da installare**: contiene la parte backend, da adattare.

## Cosa fa

**Sessioni:** quante sono e quanto pesano.

![Elenco delle sessioni con il contesto usato](docs/immagini/sessioni.png)

**Composizione:** cosa occupa il contesto, categoria per categoria, e quanto durerà la cache.

![Composizione del contesto di una sessione](docs/immagini/composizione.png)

**Verdetto:** una riga sotto il prompt dice se continuare o fare `/clear`.

![Riga di stato verde, gialla e rossa](docs/immagini/statusline.png)

**Ripresa:** dopo `/clear`, un comando ricarica messaggi e risposte, senza gli output dei comandi.

![Uso di /clear e /riprendi](docs/immagini/riprendi.png)

**Memoria:** le note collegate tra loro, come grafo.

![Grafo delle note di memoria](docs/immagini/grafo.png)

## Il codice

| File | Cosa fa |
|---|---|
| [`sessioni.py`](codice/sessioni.py) | Legge le trascrizioni: contesto, composizione, cache, ultimi messaggi. Esce in JSON |
| [`riprendi.py`](codice/riprendi.py), [`riprendi.md`](codice/riprendi.md) | Estrae la conversazione precedente; comando `/riprendi` |
| [`consiglio.py`](codice/consiglio.py) | Verdetto per la status line (`python3 consiglio.py prova` per il controllo) |
| [`genera.py`](codice/genera.py) | Grafo delle note (nodi: note, archi: `[[link]]`). Usa [force-graph](https://github.com/vasturiano/force-graph) |
| [`memoria.ts`](codice/memoria.ts), [`grafo-route.ts`](codice/grafo-route.ts) | Lettura dei file di contesto e rotta del grafo |

## Approfondire

- [Il ragionamento](docs/RAGIONAMENTO.md): domande, prove, errori, scelte
- [Architettura e dati](docs/ARCHITETTURA.md)
- [Scheda in PDF](docs/Filo-scheda.pdf)

---

Progetto indipendente, non affiliato ad Anthropic. Le immagini sono prodotte dagli script di questa repo su **dati inventati**; la veste grafica è semplificata rispetto all'interfaccia usata. Il formato delle trascrizioni non è un'API pubblica e può cambiare.
