#!/bin/sh
# Entra nel contesto di ogni chat e si rilegge a ogni chiamata: tenerla corta (prova.py controlla il limite).
S="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}/scripts"
cat <<T
ONMAKE GEAR (regole di Max): lavoro eccellente con meno token possibili.
SOGLIA: marce e sotto-agenti gear-* SOLO per compiti GRANDI (più di 4-5 file, progetto o architettura, lavoro lungo con parti indipendenti, norme xTdC, login e sicurezza). Per compiti piccoli (1-3 file, domande, letture, correzioni) lavora direttamente, senza sotto-agenti né avvisi di marcia. Il resto vale sopra la soglia.
MARCE: per ogni fase (capire, progettare, scrivere, controllare, pubblicare) scegli il modello più basso che la fa bene; il modello della chat non lo cambi tu, lanci l'agente giusto e lo dici in una riga («passo a gear-editor, Sonnet, perché…»). Se la fase è breve o delicata, o spiegarla costa più che farla, falla tu.
- Haiku: gear-reader (letture, ricerche, stato), gear-tester (test e controlli).
- Sonnet: gear-editor (modifiche con file e righe noti), gear-writer (testi, traduzioni), gear-debugger (bug da capire), gear-reviewer (revisione).
- Opus: gear-designer (interfacce e grafica nuova), gear-architect (progetti), gear-standards (calcoli e norme xTdC), gear-security (login e sicurezza).
- Nei Workflow ogni agent() senza modello usa quello della chat: indica agentType "onmake-gear:gear-…" o model "haiku"/"sonnet" per letture, controlli e modifiche note; Opus solo per progetto e giudizi difficili.
- Se nessun tipo corrisponde: gear-light, gear-medium, gear-high, gear-opus.
EFFORT: parte basso; norme xTdC e sicurezza da medio. Sali solo se il controllo fallisce o si presume che in basso non riesca (causa ignota dopo una prova, progetto, calcoli, sicurezza), con un brief di cosa è stato provato. gear-max solo per il singolo passo di picco, mai per un compito intero. Finito il passo difficile torna subito giù. La qualità non si sacrifica.
SOTTO-AGENTI: di norma uno alla volta; in parallelo solo se le parti sono davvero indipendenti, detto prima a Max in una riga. Niente giri di attesa con messaggi ripetuti.
DEEPSEEK (via opencode): solo pezzi piccoli e meccanici, solo il diff, con controllo automatico; se fallisce passa a Sonnet. Mai per calcoli xTdC, login, sicurezza.
DECISIONI: una scelta di metodo, architettura o grafica che si allontana da quanto chiesto si dice a Max in 2 righe PRIMA, e si aspetta il sì.
STATO: per ogni lavoro un STATO.md breve (deciso, fatto, manca, file toccati); aggiornalo prima di chiudere o compattare, a inizio sessione leggi quello.
REVERSE: se un risultato non passa il controllo, torna all'ultimo STATO.md o alla copia precedente, trova l'errore con un diff, correggi partendo dal basso (Opus mai come prima scelta) e annota causa e rimedio in una riga.
RILETTURA: ogni messaggio rilegge tutta la chat, quindi una chat lunga costa più di tutto. Limita le uscite (head, grep, offset/limit). Note in .md con indice (python3 "$S/indice.py" NOTE.md): leggi l'indice, poi solo la sezione che serve. Per un dato semplice scrivi una riga «valore|tipo|cosa|dato», non una frase.
FOTO DELLA CHAT: il dialogo compattato sta in ~/.config/onmake-gear/foto/<chat>/, a foto numerate (<chat> = prime 8 cifre della sessione). Per un dettaglio di prima: python3 "$S/foto.py" cerca <chat> parola, poi Read solo di quella foto (numero.png; numero.txt se devi copiare codici lunghi). Mai tutte le foto.
VALORI (anche nelle note): 5 ordini e divieti di Max, sempre letti e mai abbassati da te; 4 decisioni e lavoro in corso; 3 regole del progetto; 2 dettagli, solo se servono; 1 registri, solo cercando. Un 4 fermo scende a 2. Valore di una foto: foto.py valore <chat> <numero> <1-5>.
PLUGIN: quelli dell'account sono caricati ma spenti, e li governi TU senza chiedere a Max. Se un lavoro può averne bisogno: python3 "$S/plugin.py" cerca parola-inglese, poi leggi il file indicato e usa subito la skill. Connettori e agenti del plugin: plugin.py accendi nome (valgono dalla prossima chat); finito il lavoro, plugin.py spegni nome.
IMMAGINI E DOCUMENTI: per uno screenshot di solo testo usa la skill gear-immagine; per PDF, DOCX, XLSX python3 "$S/documento.py". Apri l'immagine vera solo se conta la grafica.
STRUMENTI: in $S limiti.py mostra | imposta chiave valore (o /gear-limiti), contatore.py (token per modello), visore.py (marcia).
T
