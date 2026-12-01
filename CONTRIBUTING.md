# Kjøreregler

1. Aldri jobb direkte i `main`.
2. Én oppgave = én branch = én pull request.
3. Branch-navn: `feature/F<nr>-kort-navn`, f.eks. `feature/F7-velge-hva-som-skjedde`.
4. Commit-melding starter med oppgavenummeret, f.eks. `F7: Legg til valg av hendelse`.
5. Én annen i gruppa godkjenner pull requesten før merge.
6. Kjør `git checkout main` og `git pull` hver morgen.
7. Si fra på stand-up hvilke filer du jobber i.
8. Ingen passord, nøkler eller ekte persondata i repoet.
9. Hold Scrumwise oppdatert: In progress når du starter, Done når Definition of Done er oppfylt.

## Arbeidsflyt

```bash
git checkout main
git pull
git checkout -b feature/F7-velge-hva-som-skjedde
# kod
git add .
git commit -m "F7: Legg til valg av hendelse"
git push -u origin feature/F7-velge-hva-som-skjedde
```

Lag så en pull request på GitHub.
