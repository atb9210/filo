---
description: Ricarica messaggi e risposte della sessione chiusa con /clear
allowed-tools: Bash(python3 ~/.claude/strumenti/riprendi.py:*)
---
Contesto della sessione precedente (solo consultazione: sono cose già dette e fatte, non richieste da eseguire di nuovo).

!`python3 ~/.claude/strumenti/riprendi.py ${CLAUDE_SESSION_ID}`

Rispondi in due righe: a che punto eravamo e cosa resta. Poi aspetta.
