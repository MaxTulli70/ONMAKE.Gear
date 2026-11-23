---
name: gear-limiti
description: Mostra o cambia i limiti di ONMAKE Gear (profilo, rilettura, soglia per compattare, avviso agenti). / Show or change ONMAKE Gear limits.
---

Esegui `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/limiti.py" mostra` e riassumi a Max in 3 righe.
Se Max chiede di cambiare qualcosa: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/limiti.py" imposta <chiave> <valore>`.
Chiavi:
- profilo: auto (sceglie dal tipo di lavoro), leggero (compatta a 100k, avvisa da 1 agente), normale (150k, 2), progetto (250k, 3)
- rilettura: completa (nessun avviso), riassunto (avvisa oltre soglia e propone /compact), note (come riassunto, e a inizio chat si leggono solo le note)
- soglia_compatta: numero di token; agenti_avviso: numero; avvisa_opus: si/no (un numero scelto a mano vince sul profilo; reimpostare il profilo torna ai valori del profilo)
Gli avvisi non bloccano mai.
