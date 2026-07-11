# LunaEditor v2.0

LunaEditor (tidigare *AetherLink Editor*) är en portabel, lokalfokuserad och lättviktig texteditor byggd i Python för både Windows och Linux. Utvecklad med en strikt **Zero-Cloud**-filosofi för att säkerställa fullständig intellektuell suveränitet, integritet och oberoende från externa molninfrastrukturer och stängda ekosystem.

## Funktioner

- **Zero-Cloud-arkitektur:** Ingen telemetri, ingen spårning och inga nätverksberoenden. Data stannar helt i minnet och på lokala diskar.
- **Portabel exekvering:** Körs direkt via källkodsskriptet (`lunaeditor.v2.0.py`) eller kan kompileras till en helt fristående binär.
- **Korsplattform:** Native stöd för Linux-distributioner och Windows utan behov av tunga frameworks.
- **Minimalistiskt fotavtryck:** Optimerad för prestanda och snabb uppstart utan onödig kodballast.

## Arkitektur & Filosofi

Projektet är djupt rotat i principerna kring öppen källkod och decentralisering. Verktyget är byggt för utvecklare och systemadministratörer som kräver full kontroll över sin text- och kodmiljö utan proprietär inblandning eller påtvingad molnfunktionalitet.

## Installation och exekvering

### Förutsättningar

- Python 3.8 eller högre.

### Kör från källkod

Klona repot och exekvera skriptet direkt via terminalen:

```bash
git clone [https://github.com/SGJohansson/LunaEditor.git](https://github.com/SGJohansson/LunaEditor.git)
cd LunaEditor
python3 lunaeditor.v2.0.py
```


Kompilering till portabel binär
För att bygga en fristående binär som kan köras utan installerad Python-miljö kan pyinstaller användas:

```Bash
pip install pyinstaller
pyinstaller --onefile --windowed lunaeditor.v2.0.py
```
Licens
Detta projekt är distribuerat och licensierat under GPL-3.0-licensen. Se filen LICENSE för den fullständiga licenstexten.
