# F34 Brukertest: tid og uoppfordret bruk

Mål: finne ut **hvor lang tid en registrering tar** og **om testpersonen registrerer uoppfordret**.

- **Tid** måles av appen (fra «Registrer» på jobbkortet til registreringen er lagret).
  Se den under **Profil → Tidsbruk**, eller på hver registrering under **Profil → Mine data**.
- **Uoppfordret** kan ikke appen måle. Det noterer testlederen i skjemaet under.

## Før testen

1. Kjør `python app/main.py` og logg inn som testbruker (f.eks. Ola).
2. Sjekk at det finnes jobber i dag (Hjem viser «NÅ: JOBB x AV y»).
3. Fortell testpersonen at det er appen som testes, ikke personen.

## Scenario (les høyt)

> «Du er montør og har akkurat montert et nytt vindu hos Kari Nordmann. Jobben er ferdig,
> og du skal videre til neste kunde.»

Si **ingenting mer**. Ikke nevn «registrer», og ikke pek på skjermen.

## Hva teller som uoppfordret?

| Svar | Når |
|---|---|
| **Ja** | Testpersonen registrerer jobben selv, uten hint. |
| **Med hint** | Testpersonen trenger et lite hint («Er det noe du skal gjøre i appen?»). |
| **Nei** | Testlederen må si at jobben skal registreres. |

## Skjema (én rad per testperson)

| # | Testperson | Uoppfordret? (Ja / Med hint / Nei) | Tid fra appen (sek) | Antall trykk | Nølte hvor? | Kommentar |
|---|---|---|---|---|---|---|
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| 4 | | | | | | |
| 5 | | | | | | |

**Antall trykk:** tell trykk fra jobbkortet til «Registrert». Kravet i F8 er maks 4.

## Etter testen

- **Snitt tid:** ______ sek (se Tidsbruk)
- **Uoppfordret:** ____ av ____ testpersoner
- **Innenfor 4 trykk:** ____ av ____ testpersoner
- **Hva bør endres?**

Spør gjerne testpersonen om å se på **Tidsbruk** sammen med dere: «Er det noe her som overrasker deg?»
