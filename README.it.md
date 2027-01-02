<p align="center"><img src="docs/gear-hero.it.png" alt="ONMAKE Gear: cinque marce da LIGHT a MAX più la REVERSE. Si parte dalla prima." width="100%"></p>

# ONMAKE Gear

[English](README.md) · [onmake.it](https://www.onmake.it/it/gear/) · libero e gratuito, licenza MIT · versione 0.8.4

**Un plugin per Claude Code che sceglie la marcia giusta per ogni lavoro.** Parte dal modello più leggero che può farlo bene, sale solo se un controllo fallisce e torna giù appena il passo difficile è finito. Ricorda le chat lunghe senza rileggerle e ti mostra, mentre lavori, chi sta usando i token.

```
claude plugin marketplace add MaxTulli70/ONMAKE.Gear
claude plugin install onmake-gear@onmake
```

## Le marce

| Marcia | Modello | Effort | Agenti |
|---|---|---|---|
| **1 LIGHT** | Haiku | basso | `gear-reader` letture, ricerche, stato · `gear-tester` test e controlli |
| **2 MEDIUM** | Sonnet | basso, poi medio | `gear-editor` modifiche con file e righe noti · `gear-writer` testi e documentazione |
| **3 HIGH** | Sonnet | basso, poi alto | `gear-debugger` bug da capire · `gear-reviewer` revisione del codice |
| **4 OPUS** | Opus | basso, poi alto | `gear-architect` progetti · `gear-designer` interfacce · `gear-standards` calcoli e norme · `gear-security` sicurezza |
| **5 MAX** | Opus | massimo | `gear-max`, per un solo passo di picco |
| **R REVERSE** | | | torna all'ultimo stato buono e corregge ripartendo dalla prima |

I lavori piccoli restano nella chat, senza agenti. I progetti partono direttamente dalla quarta. Ogni cambio avviene fra un'operazione e l'altra ed è annunciato in una riga. È una guida per la chat, che decide fase per fase.

Ogni lavoro tiene uno `STATO.md` breve (deciso, fatto, manca, file toccati): la sessione dopo legge quello, non tutta la conversazione.

## La memoria a foto

Ogni messaggio fa rileggere la chat, quindi una chat lunga è ciò che consuma più token. Prima di ogni compattazione Gear fotografa il dialogo in immagini numerate e scrive un catalogo. Quando serve un dettaglio di prima, l'AI cerca nel catalogo e apre **solo quella foto**.

<p align="center"><img src="docs/gear-memoria.it.png" alt="Catalogo con numero, valore, data, token e argomento, e sotto la foto 001 a tre colonne" width="100%"></p>

Ogni argomento ha un valore, da 1 a 5:

| Valore | Cosa | Come viene trattato |
|---|---|---|
| **5** | ordini e divieti dell'utente | riproposti dopo ogni compattazione; l'AI non può abbassarli |
| **4** | decisioni e lavoro in corso | letti quando si riprende |
| **3** | lavoro normale | letto se serve |
| **2** | dettagli e continuazioni | solo cercandoli |
| **1** | registri | solo cercandoli |

Il valore iniziale viene dalle parole che usi (italiano, inglese, tedesco, francese, spagnolo) e si può correggere.

## La barra e il pannello

Sopra il campo di scrittura una barra mostra marcia, strumento in uso, agenti, token e indice di ottimizzazione. Si apre a tendina con tre viste: live, workflow, totale chat.

<p align="center"><img src="docs/gear-barra.it.png" alt="La barra di Gear aperta: contagiri, tabella degli agenti e chi ha usato i token" width="100%"></p>

Il tasto ↗ apre il pannello nel browser: agenti uno per uno, linea del tempo, avanzamento, token per modello e per marcia. Si aggiorna ogni 5 secondi.

<p align="center"><img src="docs/gear-pannello.it.png" alt="Il pannello di Gear: marcia, agenti, tempo, token, tabella delle marce e avanzamento, con dati di esempio" width="100%"></p>

## I plugin restano spenti finché non servono

Con molti plugin nell'app desktop, ogni chat si porta dietro l'elenco di tutte le loro skill. Gear può tenerli spenti: l'AI cerca la skill, la legge e la usa subito. Accende il plugin solo se servono i suoi connettori, e quelli di sicurezza non può spegnerli.

## Misure

| Cosa | Risultato | Come è stato misurato |
|---|---|---|
| Chat in foto invece che in testo | circa 66% di token in meno | stima su una parte di una chat di lavoro vera |
| Ritrovare un dettaglio | 5 risposte giuste su 5, 4 foto aperte su 401 | un'AI che non conosceva la chat, a cui era stato spiegato come cercare |
| Skill elencate all'avvio | da 1.161 a 186 | un account con 112 plugin, 110 spenti |
| Aggiornare barra e pannello | da 3,6 a 0,4 secondi | trascrizione di 522 MB, rispetto alla 0.8.2 |

Sono misure nostre su casi nostri: il risultato cambia con il lavoro e con la lunghezza delle chat. «Modelli leggeri», nella barra, è la quota di token spostata su modelli più leggeri, non token in meno.

## Comandi

| Comando | A cosa serve |
|---|---|
| `/gear-limiti` | mostra o cambia profilo (auto, leggero, normale, progetto) e soglie |
| `/gear-immagine` | trasforma screenshot, PDF, DOCX, XLSX e PPTX in testo leggero |
| `/gear-pannello` | apre il pannello |
| `/gear-off` · `/gear-on` | spegne e riaccende Gear |
| `scripts/foto.py cerca <chat> parola` | cerca nel catalogo; `<chat>` sono le prime 8 cifre della sessione |
| `scripts/plugin.py stato` · `cerca` · `accendi` · `spegni` | governa i plugin dell'account |
| `scripts/contatore.py` | token per modello e per marcia |

Gear avvisa quando il contesto arriva al 60% della soglia scelta, quando un risultato è molto lungo e quando girano troppi agenti. Avvisa, non blocca.

## Dati e requisiti

- **Gear lavora sul tuo computer.** Legge le trascrizioni locali di Claude Code e non usa la rete. Una foto entra nella chat solo quando l’AI la apre, come ogni altro file.
- **Le foto contengono i tuoi messaggi.** Stanno in `~/.config/onmake-gear/foto`, fuori dai progetti. Password e chiavi riconosciute vengono coperte, ma non è una garanzia.
- **Modifiche alle impostazioni.** Accendere e spegnere plugin, o cambiare soglia, scrive in `~/.claude/settings.json`; per i plugin viene salvata prima una copia.
- **Requisiti.** Python 3; [Pillow](https://pypi.org/project/pillow/) per le foto (senza, restano i testi); [MarkItDown](https://github.com/microsoft/markitdown) per i documenti. La lettura degli screenshot usa il riconoscimento del Mac.
- **Gear è gratuito.** Il pannello mostra anche una stima in dollari: è il valore dei token di Claude a prezzo di listino (`~/.config/onmake-gear/prezzi.json`), non una spesa per Gear.
- **Lingue** di barra e pannello: italiano, inglese, tedesco, francese, spagnolo.

Nel terminale la marcia si può avere anche nella riga di stato: in `~/.claude/settings.json` metti `"statusLine": {"type": "command", "command": "python3 /percorso/onmake-gear/scripts/statusline.py"}`.

## Altre AI

`sh portabile/installa-altre-ai.sh` aggiunge una versione compatta delle regole a opencode, DeepSeek Harness, Codex, Gemini e Cursor, con una copia dei file di prima. `--togli` la rimuove. Per Codex c'è anche [`portabile/GEAR-codex.md`](portabile/GEAR-codex.md), con le marce sui modelli GPT.

## Licenza

MIT. Un progetto di [ONMAKE](https://www.onmake.it).
