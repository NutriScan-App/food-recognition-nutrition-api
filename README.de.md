<div align="center">

<h1>Lebensmittelerkennung und Nährwerte-API</h1>

<p><b>Sende ein Mahlzeitenfoto, ein Packungsetikett oder eine Textzeile. Du bekommst Kalorien, Makros, 21 Nährstoffe pro Lebensmittel und einen NutriScore zurück, als JSON.</b><br>
Lauffähige Beispiele für die NutriScan API in curl, Python und Node.js, mit einem MCP-Server für KI-Agents.</p>

<p>
<a href="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml/badge.svg"></a>
<img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white">
<img alt="Node.js 18+" src="https://img.shields.io/badge/node-18%2B-5FA04E?logo=nodedotjs&logoColor=white">
<img alt="Keine Abhängigkeiten" src="https://img.shields.io/badge/dependencies-none-2ea44f">
<a href="examples/mcp-nutrition-server"><img alt="MCP-Server" src="https://img.shields.io/badge/MCP-server-d97757"></a>
<a href="LICENSE"><img alt="MIT-Lizenz" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p><a href="#ausprobieren">Ausprobieren</a> · <a href="#beispiele">Beispiele</a> · <a href="#mcp-server">MCP-Server</a> · <a href="#clients-für-python-und-nodejs">Clients</a> · <a href="https://nutriscan.app/de/api/docs/">API-Doku</a></p>

<p><a href="README.md">English</a> · <b>Deutsch</b> · <a href="README.fr.md">Français</a> · <a href="README.es.md">Español</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.webp">
  <img alt="Ein Foto von gegrilltem Hähnchen mit Quinoa und Brokkoli und das Ergebnis, wie es eine App anzeigen könnte: NutriScore A, 501 kcal, 57,1 g Protein, 45,4 g Kohlenhydrate, 9,3 g Fett und eine Zeile pro Lebensmittel mit Portion und Kalorien" src="docs/hero-light.webp" width="520">
</picture>

<sub>Ein Beispielergebnis für diesen Teller, so dargestellt, wie deine App es anzeigen könnte.</sub>

</div>

<br>

Die NutriScan API ist die Engine hinter dem Mahlzeiten-Scan in der [NutriScan App](https://nutriscan.app/de/) (150.000+ Downloads, Bewertung 4,6), bereitgestellt als ein HTTPS-Endpunkt. Du sendest ein Foto oder einen Satz. Die Antwort nennt das Gericht, listet jedes Lebensmittel mit seiner Portion auf und liefert Kalorien, Makros, 13 Mikronährstoffe und eine NutriScore-Note von A bis E.

In diesem Repo liegen Beispiele, die du mit einem kostenlosen Test-Key in einer Minute ausführst. Die geschriebene Doku steht unter [nutriscan.app/de/api/docs](https://nutriscan.app/de/api/docs/).

## Ausprobieren

Melde dich unter [platform.nutriscan.app](https://platform.nutriscan.app) mit deiner E-Mail-Adresse an und kopiere einen Test-Key. Er kostet nichts.

```sh
export NUTRISCAN_KEY="ns_test_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"

curl https://platform-api.nutriscan.app/v1/scans \
  -H "Authorization: Bearer $NUTRISCAN_KEY" \
  -H "Content-Type: application/json" \
  -d '{"type": "meal", "image_url": "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp"}'
```

```json
{
  "id": "scn_SzAxwr3Bm1JFu7TmtTGY6p6v",
  "status": "succeeded",
  "meal": {
    "name": "Grilled chicken with rice and salad",
    "nutri_score": "B",
    "nutri_score_reason": "Lean protein and vegetables balance the rice; moderate sodium from the marinade.",
    "totals": {
      "calories": 515.0, "protein_g": 51.9, "carbs_g": 47.7, "fat_g": 11.1,
      "fiber_g": 2.2, "sugar_g": 1.6, "saturated_fat_g": 2.3, "trans_fat_g": 0.0,
      "micros": { "sodium_mg": 457.0, "potassium_mg": 645.0, "iron_mg": 4.2, "vitamin_c_mg": 14.0 }
    }
  },
  "items": [
    {
      "name": "Grilled chicken breast",
      "portion": { "value": 150, "unit": "g", "display": "150 g" },
      "grams": 150,
      "calories": 248.0, "protein_g": 46.5, "carbs_g": 0.0, "fat_g": 5.4,
      "source": "food_db"
    }
  ],
  "test_mode": true,
  "credits_used": 0
}
```

Das ist eine echte Antwort, gekürzt. Die vollständige hat 13 Felder in `micros` und 3 Einträge in `items`. Ein Test-Key sieht sich dein Foto nicht an. Er liefert dieses feste Beispielergebnis (bei `label`-Scans eine Packung griechischer Joghurt) und verbraucht keine Credits. Das JSON hat dasselbe Format wie ein Live-Scan, du kannst also deinen Parser und deine Screens bauen, bevor du etwas bezahlst.

## Drei Eingaben, ein Endpunkt

Alles geht an `POST /v1/scans`. Das Feld `type` wählt die Eingabe, und alle drei liefern dasselbe JSON.

| Du sendest | `type` | Was zurückkommt | Beispiel |
| --- | --- | --- | --- |
| Ein Foto von einem Teller, einer Schüssel oder einer Take-away-Box | `meal` | Das Gericht, jedes Lebensmittel mit geschätzter Portion, Nährstoffe pro Lebensmittel und für die Mahlzeit | [Python](examples/food-recognition-api-python), [Node.js](examples/food-recognition-api-node) |
| Ein Foto von der Nährwerttabelle auf einer Packung | `label` | Die Tabelle als JSON, pro Packung oder pro Portion | [Etiketten-OCR](examples/nutrition-label-ocr-api) |
| Ein Satz wie "2 eggs and a slice of toast" | `text` | Kalorien und Nährstoffe für das, was der Satz beschreibt | [Text zu Makros](examples/calorie-api-text-to-macros) |

Jedes Ergebnis enthält 21 Nährstoffe für die Mahlzeit und für jedes Lebensmittel (Kalorien, 7 Makrofelder, 13 Mikronährstoffe), einen NutriScore mit einer Begründung in einem Satz und Namen in einer von 12 Sprachen.

## Lebensmittelsuche

`GET /v1/foods/search?q=apple` findet Lebensmittel nach Namen, und `GET /v1/foods/{id}` liefert ein Lebensmittel über seine ID. Jedes Lebensmittel hat eine Portion, Nährwerte pro Portion und pro 100 g und seine Portionseinheiten. Eine Suche kostet 3 Credits, ein Abruf 1; ein Testschlüssel ist kostenlos und kennt drei Beispiel-Lebensmittel. Der Schlüssel braucht den Scope `search`.

```sh
curl "https://platform-api.nutriscan.app/v1/foods/search?q=apple&limit=5" \
  -H "Authorization: Bearer $NUTRISCAN_KEY"
```

Beispiel: [`food-search-api`](examples/food-search-api). Referenz: [Doku zur Lebensmittelsuche](https://nutriscan.app/de/api/docs/foods).

## Beispiele

Jeder Ordner ist ein kleines Programm ohne Abhängigkeiten. Kopiere die Datei, die du brauchst.

| Ordner | Was er macht |
| --- | --- |
| [`food-recognition-api-python`](examples/food-recognition-api-python) | Scannt ein Foto von der Festplatte oder per URL und gibt das Gericht, den NutriScore und eine Zeile pro Lebensmittel aus |
| [`food-recognition-api-node`](examples/food-recognition-api-node) | Dasselbe in Node.js mit dem eingebauten `fetch` |
| [`nutrition-label-ocr-api`](examples/nutrition-label-ocr-api) | Liest die Nährwerttabelle auf einem Packungsfoto und gibt sie als Tabelle oder JSON aus |
| [`calorie-api-text-to-macros`](examples/calorie-api-text-to-macros) | Macht aus einer getippten Mahlzeit Kalorien und Makros, mit sicheren Wiederholungen |
| [`food-search-api`](examples/food-search-api) | Findet Lebensmittel nach Namen und ruft eines über seine ID ab, mit Nährwerten pro Portion und pro 100 g |
| [`streaming-food-scan`](examples/streaming-food-scan) | Zeigt die erkannten Lebensmittel an, während der Scan noch läuft (Server-Sent Events) |
| [`meal-photo-calorie-api-web-app`](examples/meal-photo-calorie-api-web-app) | Eine Web-App in einer Datei: Du lädst ein Foto hoch und siehst die Ergebniskarte. Der Key bleibt auf dem Server |
| [`food-logging-api-telegram-bot`](examples/food-logging-api-telegram-bot) | Ein Telegram-Bot, der eine Mahlzeit aus einem Foto oder einer Nachricht protokolliert |
| [`indian-food-nutrition-api`](examples/indian-food-nutrition-api) | Ein Text-Scan einer indischen Mahlzeit, mit Namen auf Englisch oder Hindi |
| [`mcp-nutrition-server`](examples/mcp-nutrition-server) | Konfigurationsdateien für Claude Code, Claude Desktop, Codex und Cursor |

Führe jedes davon im Repo-Stammverzeichnis aus:

```sh
git clone https://github.com/NutriScan-App/food-recognition-nutrition-api && cd food-recognition-nutrition-api
python3 examples/food-recognition-api-python/scan_photo.py
```

## MCP-Server

KI-Agents können denselben Scan über den gehosteten MCP-Server unter `https://platform-api.nutriscan.app/mcp` aufrufen. Er hat fünf Tools: `analyze_meal`, `get_scan`, `search_foods`, `get_food` und `get_usage`. In Claude Code:

```sh
claude mcp add --transport http nutriscan https://platform-api.nutriscan.app/mcp \
  --header "Authorization: Bearer $NUTRISCAN_KEY"
```

Konfigurationen für die Claude Desktop App, Codex und Cursor liegen in [`examples/mcp-nutrition-server`](examples/mcp-nutrition-server). Das Registry-Manifest ist [`server.json`](server.json).

## Clients für Python und Node.js

Zwei kleine Clients liegen in [`packages/`](packages). Jeder ist eine einzige Datei ohne Abhängigkeiten. Sie wählen für dich `image_url` oder `image_base64`, senden bei jedem Scan einen Idempotency-Key, damit eine Wiederholung nie doppelt kostet, und werfen einen einzigen Fehlertyp, der den Fehlercode der API enthält.

```python
from nutriscan import NutriScan

ns = NutriScan()                      # reads NUTRISCAN_KEY
result = ns.scan("lunch.jpg")         # a path, bytes or an https URL
print(result["meal"]["name"], result["meal"]["totals"]["calories"])
```

```js
import { NutriScan } from "nutriscan";

const ns = new NutriScan();           // reads NUTRISCAN_KEY
const { meal } = await ns.scan({ text: "2 eggs and a slice of toast" });
console.log(meal.name, meal.totals.calories);
```

Installiere den Client, den du brauchst:

```sh
pip install nutriscan      # Python 3.9+
npm install nutriscan      # Node.js 18+
```

## Für Coding-Agents

Verweise deinen Agent auf [`AGENTS.md`](AGENTS.md) und [`openapi.yaml`](openapi.yaml). Zusammen enthalten sie den Endpunkt, die Request-Felder, das Ergebnisschema und jeden Fehlercode. Das reicht, um eine Integration zu schreiben, ohne einen Browser zu öffnen. Die Spezifikation lässt sich auch in Postman und andere API-Tools importieren.

## Preise

Test-Keys sind kostenlos. Live-Scans verbrauchen Prepaid-Credits zu je $0,001. Ein typisches Mahlzeitenfoto verbraucht etwa 65 Credits, das sind etwa $0,065. Pakete beginnen bei $49, Credits verfallen nie, und es gibt kein Abo. Jedes Ergebnis nennt seine genauen Kosten in `credits_used`. Details stehen auf der [Preisseite](https://nutriscan.app/de/api/pricing).

## Limits

- Fotos sind JPEG, PNG oder WebP, bis 10 MB. HEIC wird noch nicht unterstützt.
- Ein Scan kann bis zu 95 Sekunden dauern. Setze dein HTTP-Timeout auf 100 Sekunden oder nutze Streaming.
- 60 Scans pro Minute und Konto. Für mehr schreib an support@nutriscan.app.
- Die Lebensmittelsuche braucht einen Schlüssel mit dem Scope `search` und ist auf 60 Aufrufe pro Minute und Konto begrenzt. Schlüssel, die vor dem 1. Dezember 2026 erstellt wurden, können nur scannen.
- Es gibt keinen Barcode-Endpunkt. Für ein verpacktes Lebensmittel sende ein Foto der Nährwerttabelle.
- Die Zahlen sind Schätzungen für das Food-Logging. Nutze sie nicht für medizinische Entscheidungen.

Die vollständige Liste steht auf der [Limits-Seite](https://nutriscan.app/de/api/docs/limits), und jeden Fehlercode findest du auf der [Fehler-Seite](https://nutriscan.app/de/api/docs/errors).

## Was hier Open Source ist

Der Code in diesem Repo steht unter der MIT-Lizenz. Kopiere ihn in dein Produkt. Die API, die er aufruft, ist ein gehosteter, kostenpflichtiger Dienst, für den die [NutriScan-Nutzungsbedingungen](https://nutriscan.app/terms-of-use) gelten.

Wenn ein Beispiel einen Fehler hat, öffne ein Issue. Bei Fragen zu deinem Konto oder deinen Scans schreib an support@nutriscan.app.

## Lizenz

MIT
