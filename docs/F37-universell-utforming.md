# F37 Sjekke universell utforming

**Mål:** Sjekke at appen kan brukes av alle, og rette det som ikke holder.

**Krav vi sjekker mot:** WCAG 2.1 nivå AA. Det er kravet i *forskrift om universell utforming av IKT-løsninger* (Uutilsynet, uutilsynet.no).

**Hva er sjekket:**
1. **Automatisk gjennomgang av koden.** (48 treff på kontrast før, hvorav 2 var feiltreff og 2 dekorative ikoner, altså 44 reelle feil.) Et skript leste alle filene i `app/` og fant:
   - alle tekster og ikoner med farge og størrelse
   - bakgrunnen de står på
   - kontrasten mellom tekst og bakgrunn
   - tekst under 14 px
   - knapper som er mindre enn 48 px
2. **Manuell gjennomgang** av alle funnene, siden skriptet ikke alltid ser riktig bakgrunn.
3. **Test i appen** på mobilbredde: innlogging, Hjem, registrering og Profil.

Alle endringer i koden er merket med kommentaren `# F37`. Søk etter `F37` i VS Code for å se dem.

---

## Oppsummering

| WCAG-krav | Hva kravet sier | Før | Etter |
|---|---|---|---|
| **1.4.3** Kontrast (minimum) | Tekst skal ha kontrast på minst **4.5:1** mot bakgrunnen (3:1 for stor tekst) | ❌ 44 steder for lav | ✅ Rettet |
| **1.4.11** Kontrast for ikke-tekstlig innhold | Ikoner og knapper som trengs for å forstå skjermen, skal ha minst **3:1** | ❌ Menyen og piler for lave | ✅ Rettet |
| **1.4.4** Endring av tekststørrelse | Tekst skal kunne leses og forstørres | ⚠️ 25 tekster på 11–13 px | ✅ Minst 14 px. ⏳ Stor skrift på telefonen ikke testet |
| **2.5.5 / 2.5.8** Størrelse på trykkflater | Knapper skal være store nok til å treffe (anbefalt 44×44 px) | ❌ Kryss for å fjerne bilde var 22×22 px | ✅ 44×44 px |
| **1.4.1** Bruk av farge | Informasjon skal ikke bare vises med farge | ✅ OK | ✅ OK |
| **1.1.1 / 4.1.2** Tekst og navn på knapper | Knapper og ikoner skal ha tekst eller navn (for skjermleser) | ✅ OK i koden | ⏳ Ikke testet med skjermleser |
| **1.2 / 1.3.3** Alternativ til tale og lyd | Det skal finnes en annen måte enn tale | ✅ OK (Snakk og Skriv) | ✅ OK |
| **2.2.1** Justerbar tidsbegrensning | Brukeren skal ha nok tid | ⚠️ Angre-knappen forsvinner etter 5 sek | ⚠️ Forslag til gruppa (se under) |
| **3.3.1** Identifikasjon av feil | Feil skal forklares med tekst | ⚠️ Feilmelding i lys rød (3.6:1) | ✅ Mørkere rød (6:1) |

---

## 1. Kontrast (WCAG 1.4.3 og 1.4.11)

Kontrast er hvor godt teksten skiller seg fra bakgrunnen. Det er ekstra viktig for montører som bruker appen ute i sollys.

| Farge før | Brukt til | Kontrast før | Farge etter | Kontrast etter | Filer |
|---|---|---|---|---|---|
| `#777777` grå | Undertekster, forklaringer | 4.1:1 ❌ | `#666666` | 5.2:1 ✅ | hjem, hva_skjedde, innlogging, jobbkort, main, onedev_hub, profil, tidsbruk¹, notat², bilde² |
| `#6B7280` grå | Tekst i Mine data og Posisjon | 4.4:1 ❌ | `#4B5563` | 6.9:1 ✅ | mine_data, posisjonsdeling |
| `#9CA3AF` lys grå | Små detaljer (slettedato o.l.) | 2.5:1 ❌ | `#4B5563` | 6.9:1 ✅ | mine_data, tidsbruk¹ |
| `grey` | Hjelpetekst | 2.4:1 ❌ | `#4B5563` | 6.9:1 ✅ | taleregistrering |
| `#78716C` grå | Tekst på «Hva skjer videre?» (F8) | 4.4:1 ❌ | `#57534E` | 7.0:1 ✅ | velg_neste_steg |
| `#D97706` oransje | «NÅ: JOBB x AV y» (F8) | 2.9:1 ❌ | `#B45309` | 4.6:1 ✅ | velg_neste_steg |
| `#16A34A` grønn | Tekst og ikoner om sletting, «raskere» | 3.0:1 ❌ | `#15803D` | 4.6:1 ✅ | posisjonsdeling, tidsbruk¹ |
| `green` / `#16A34A` | Stort hake-ikon på kvitteringen | 2.5:1 ❌ | `#15803D` | 4.6:1 ✅ | angre, registrering_flyt |
| `red` | Feilmelding ved innlogging | 3.6:1 ❌ | `#B42318` | 6.0:1 ✅ | innlogging, onedev_f14 |
| `orange` | Advarsel i kartet, hvit tekst på oransje i dagsoppsummering | 2.0:1 ❌ | `#B45309` | 4.6–5.0:1 ✅ | kart, dagsoppsummering |
| `#BBBBBB` | Pil-ikoner (›) på kort | 1.9:1 ❌ | `#767676` | 4.0:1 ✅ | profil, mine_data |
| Hvit | Initialer i den oransje sirkelen på Profil | 2.0:1 ❌ | Mørk (`MORK`) | 5.3:1 ✅ | profil |
| `#9E9E9E` med 35 % synlighet | Menyknappene som ikke er valgt | ca. 1.4:1 ❌ | `#666666`, fullt synlig | 5.7:1 ✅ | meny |

¹ På F34-branchen (Tidsbruk). ² På F13-branchen (Bilde, Skriv og Snakk).

**Menyen** var det største problemet. Knappene som ikke var valgt, var både lys grå og bare 35 % synlige, så de var nesten usynlige. Nå er alle knappene fullt synlige. Den valgte siden vises med mørk farge **og** fet tekst, så det vises på to måter og ikke bare med farge.

**Vurdert som OK, ikke endret:**
- **Oransje ikoner** ved siden av tekst (jobbkortet, «Hva skjedde?», bildemenyen) har bare 2:1. De er dekorative, fordi teksten ved siden av sier det samme, og WCAG stiller ikke kontrastkrav til dekorative ikoner. Den oransje profilfargen er derfor beholdt.
- **Grå tekst på knapper som ikke kan trykkes** (f.eks. «Registrer» før man har valgt på F8). Knapper som ikke er aktive, er unntatt fra kontrastkravet.
- **Statusmerker** (planlagt / pågår / ferdig) har mørk tekst på lys bakgrunn og god kontrast.

## 2. Tekststørrelse (WCAG 1.4.4)

25 tekster var på 11–13 px (21 på main, 3 i Tidsbruk¹, 1 i Bilde²). Alle er gjort til **minst 14 px**, så de er lettere å lese ute og på avstand.
Endret i: hva_skjedde, innlogging, jobbkort, kalde_henvendelser, kontor_status, meny, mine_data, posisjonsdeling, profil, taleregistrering, velg_neste_steg, tidsbruk¹, bilde².

⏳ **Gjenstår (manuelt):** Skru opp tekststørrelsen i telefonens innstillinger og sjekk at ingen tekst blir kuttet.

## 3. Størrelse på trykkflater (WCAG 2.5.5 / 2.5.8)

| Hva | Før | Etter |
|---|---|---|
| Kryss for å fjerne et bilde² | 22×22 px ❌ | 44×44 px trykkflate ✅ |
| Tall-merke på Bilde-knappen² | 18 px sirkel, 11 px tekst | 22 px sirkel, 14 px tekst |
| Bilde, Skriv, Snakk | 96 px høye | ✅ OK |
| Valgene på «Hva skjedde?» / «Hva skjer videre?» | Hele bredden, ca. 70 px høye | ✅ OK |
| Menyknappene | Hele bredden delt på fem, ca. 60 px høye | ✅ OK |

Dette henger sammen med F35 (store knapper for hansker).

## 4. Bruk av farge (WCAG 1.4.1)

✅ OK. Ingen informasjon vises *bare* med farge:
- Statusmerkene har tekst («ferdig», «pågår»).
- Valgt side i menyen er mørk **og** fet.
- Tidsbruk viser «raskere/tregere» med ikon **og** tekst.

## 5. Skjermleser (WCAG 1.1.1 og 4.1.2)

✅ I koden har alle ikon-knapper (`IconButton`) en `tooltip`, og alle andre knapper har synlig tekst.
⏳ **Gjenstår (manuelt):** Test med TalkBack (Android) eller VoiceOver (iPhone) at knappene leses opp riktig.

## 6. Alternativ til tale (WCAG 1.2 og 1.3.3)

✅ OK. På «Hva skjedde?» kan man velge **Snakk** (mikrofonen på tastaturet) eller **Skriv**. Alt annet kan gjøres med trykk.

## 7. Tidsbegrensning (WCAG 2.2.1)

⚠️ **Forslag til gruppa:** Angre-knappen på kvitteringen forsvinner etter **5 sekunder** (`ANGRE_SEKUNDER = 5` i `backend/database.py`). Det kan være for kort for noen, f.eks. med hansker eller nedsatt motorikk.
- Det finnes en annen vei: man kan melde feil under **Profil → Mine data**. Derfor er dette ikke et alvorlig brudd.
- Forslag: øk til 20 sekunder, eller la «Angre» stå til man trykker «Neste jobb». Ikke endret, fordi det er en designbeslutning i F10 og backend.

## 8. Feilmeldinger (WCAG 3.3.1)

✅ Feilmeldingene forklarer med tekst hva som er galt. Rød feilmelding ved innlogging hadde for lav kontrast (3.6:1) og er rettet (6:1).

---

## Gjenstår: manuell test på telefon

| Test | Hvordan | Resultat |
|---|---|---|
| Skjermleser | Slå på TalkBack/VoiceOver, gå gjennom en registrering | |
| Stor tekst | Sett tekststørrelse til størst i telefonens innstillinger | |
| Sollys | Bruk appen ute med full lysstyrke | |
| Hansker | Gjør en registrering med arbeidshansker | |
| Liggende skjerm (WCAG 1.3.4) | Snu telefonen | |

## Endringer per branch

| Branch | Hva |
|---|---|
| `feature/F37-universell-utforming` | Alle gruppas filer i `app/` (19 filer) og dette dokumentet |
| `feature/F13-legge-til-bilde` | `bilde.py`, `notat.py`, `hva_skjedde.py` |
| `feature/F34-male-tid` | `tidsbruk.py` |

Alle tre er sjekket mot main samtidig: de merges uten konflikter, og testene er grønne.
