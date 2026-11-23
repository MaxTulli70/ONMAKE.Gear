---
name: gear-immagine
description: Riduce immagini, screenshot, PDF, DOCX e XLSX a un file .md leggero (in locale, senza AI) per risparmiare token. Usalo prima di leggere questi file quando serve il testo e non la grafica.
---
- Immagini e screenshot: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/immagine.py <immagini>` (testo OCR del Mac, Apple Vision).
- PDF, DOCX, XLSX, PPTX: `python3 ${CLAUDE_PLUGIN_ROOT}/scripts/documento.py <file>` (Microsoft MarkItDown, MIT).
Leggi il `.md` creato accanto, non il file originale. Apri l'immagine vera solo se conta la grafica (colori, allineamenti, icone, impaginazione). Rispondi in una riga con i token risparmiati.
