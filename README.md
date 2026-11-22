# Gen-Zone — redazione automatizzata (laboratorio)

Repository **privato** e indipendente da AI Vision. Il sito di prova `genzone-test.local` resta su LocalWP.

## Stato attuale
- **Nessuna pubblicazione** su WordPress e nessun accesso al sito locale.
- **Nessuna chiamata Gemini o altra API AI**: i workflow usano solo Python standard.
- Un episodio di esempio in `examples/episode-001.json`, con **sei vignette** e mini-storia completa. È uno storyboard, non un nuovo fumetto da pubblicare.
- Le vignette definitive devono avere i balloon **dentro le immagini**, leggibili su PC, tablet e smartphone, senza testo sovrapposto o duplicato sotto.

## Verifica locale (Python 3.10+)
```sh
python -m unittest discover -s tests -v
python scripts/check_story.py examples/episode-001.json
python scripts/prepare_draft.py examples/episode-001.json --output build
```

Il risultato è `build/episode-001.md`, un dossier da revisionare, **non** un articolo pubblicato.

## GitHub Actions
- **Verifica editoriale Gen-Zone**: al push, nelle pull request e manualmente, testa lo schema e produce un dossier scaricabile.
- **Prepara bozza Stories**: solo manualmente, produce il dossier come artefatto, senza inviare nulla a WordPress.

## Linee guida
- Mia, Leo e Zoe sono i personaggi ricorrenti. Slang leggero, originale e senza insulti.
- Controllo umano obbligatorio su dialoghi, illustrazioni, fonti, diritti, accessibilità e idoneità per un pubblico giovane.
- Nessuna credenziale, immagine personale o token deve entrare nel repository.
- Gli script non possono pubblicare senza una successiva implementazione e una esplicita autorizzazione.

## Prossimi passi
Leggi `docs/PIANO.md`. Prima di qualsiasi integrazione con WordPress serviranno un URL HTTPS raggiungibile, credenziali applicative archiviate nei segreti GitHub e un test in modalità bozza. Il sito LocalWP non è raggiungibile dai runner GitHub.