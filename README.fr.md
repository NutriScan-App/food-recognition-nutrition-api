<div align="center">

<h1>API de reconnaissance alimentaire et de nutrition</h1>

<p><b>Envoie une photo de repas, une étiquette nutritionnelle ou une ligne de texte. Reçois en JSON les calories, les macros, 21 nutriments par aliment et un NutriScore.</b><br>
Des exemples exécutables de l'API NutriScan en curl, Python et Node.js, avec un serveur MCP pour les agents IA.</p>

<p>
<a href="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml"><img alt="Tests" src="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml/badge.svg"></a>
<img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white">
<img alt="Node.js 18+" src="https://img.shields.io/badge/node-18%2B-5FA04E?logo=nodedotjs&logoColor=white">
<img alt="Aucune dépendance" src="https://img.shields.io/badge/dependencies-none-2ea44f">
<a href="examples/mcp-nutrition-server"><img alt="Serveur MCP" src="https://img.shields.io/badge/MCP-server-d97757"></a>
<a href="LICENSE"><img alt="Licence MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p><a href="#essayer">Essayer</a> · <a href="#exemples">Exemples</a> · <a href="#serveur-mcp">Serveur MCP</a> · <a href="#clients-python-et-nodejs">Clients</a> · <a href="https://nutriscan.app/fr/api/docs/">Documentation de l'API</a></p>

<p><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a> · <b>Français</b> · <a href="README.es.md">Español</a></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.webp">
  <img alt="Une photo de poulet grillé avec du quinoa et du brocoli, et le résultat tel que ton appli pourrait l'afficher : NutriScore A, 501 kcal, 57,1 g de protéines, 45,4 g de glucides, 9,3 g de matières grasses, et une ligne par aliment avec sa portion et ses calories" src="docs/hero-light.webp" width="520">
</picture>

<sub>Un exemple de résultat pour cette assiette, affiché comme ton appli pourrait le faire.</sub>

</div>

<br>

L'API NutriScan est le moteur du scan de repas de l'[appli NutriScan](https://nutriscan.app/fr/) (150 000+ téléchargements, note de 4,6), exposé sous la forme d'un seul endpoint HTTPS. Tu envoies une photo ou une phrase. La réponse nomme le plat, liste chaque aliment avec sa portion, et donne les calories, les macros, 13 micronutriments et un NutriScore de A à E.

Ce dépôt contient des exemples que tu peux lancer en une minute avec une clé de test gratuite. La documentation écrite est sur [nutriscan.app/fr/api/docs](https://nutriscan.app/fr/api/docs/).

## Essayer

Connecte-toi sur [platform.nutriscan.app](https://platform.nutriscan.app) avec ton e-mail et copie une clé de test. Elle est gratuite.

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

C'est une vraie réponse, raccourcie. La réponse complète a 13 champs dans `micros` et 3 entrées dans `items`. Une clé de test ne regarde pas ta photo. Elle renvoie cet exemple fixe (un pot de yaourt grec pour les scans `label`) et ne consomme aucun crédit. Le JSON a le même format qu'un scan réel, donc tu peux construire ton parseur et tes écrans avant de payer quoi que ce soit.

## Trois entrées, un seul endpoint

Tout passe par `POST /v1/scans`. Le champ `type` choisit l'entrée, et les trois renvoient le même JSON.

| Tu envoies | `type` | Ce que tu reçois | Exemple |
| --- | --- | --- | --- |
| Une photo d'une assiette, d'un bol ou d'une boîte à emporter | `meal` | Le plat, chaque aliment avec une portion estimée, les nutriments par aliment et pour le repas | [Python](examples/food-recognition-api-python), [Node.js](examples/food-recognition-api-node) |
| Une photo du tableau nutritionnel d'un emballage | `label` | Le tableau en JSON, par paquet ou par portion | [OCR d'étiquette](examples/nutrition-label-ocr-api) |
| Une phrase comme « 2 œufs et une tranche de pain grillé » | `text` | Les calories et les nutriments de ce que décrit la phrase | [Texte vers macros](examples/calorie-api-text-to-macros) |

Chaque résultat contient 21 nutriments pour le repas et pour chaque aliment (les calories, 7 champs de macros, 13 micronutriments), un NutriScore avec une raison en une phrase, et des noms dans l'une des 12 langues.

## Recherche d'aliments

`GET /v1/foods/search?q=apple` trouve des aliments par leur nom, et `GET /v1/foods/{id}` renvoie un aliment par son id. Chaque aliment a une portion, les nutriments par portion et pour 100 g, et ses unités de portion. Une recherche coûte 3 crédits, une consultation 1 ; une clé de test est gratuite et connaît trois aliments d'exemple. La clé doit avoir le scope `search`.

```sh
curl "https://platform-api.nutriscan.app/v1/foods/search?q=apple&limit=5" \
  -H "Authorization: Bearer $NUTRISCAN_KEY"
```

Exemple : [`food-search-api`](examples/food-search-api). Référence : [documentation de la recherche d'aliments](https://nutriscan.app/fr/api/docs/foods).

## Exemples

Chaque dossier est un petit programme sans dépendance. Copie le fichier dont tu as besoin.

| Dossier | Ce qu'il fait |
| --- | --- |
| [`food-recognition-api-python`](examples/food-recognition-api-python) | Scanne une photo depuis le disque ou une URL et affiche le plat, le NutriScore et une ligne par aliment |
| [`food-recognition-api-node`](examples/food-recognition-api-node) | La même chose en Node.js avec le `fetch` intégré |
| [`nutrition-label-ocr-api`](examples/nutrition-label-ocr-api) | Lit le tableau nutritionnel sur la photo d'un emballage et l'affiche sous forme de tableau ou de JSON |
| [`calorie-api-text-to-macros`](examples/calorie-api-text-to-macros) | Transforme un repas saisi en calories et en macros, avec des nouvelles tentatives sans risque |
| [`food-search-api`](examples/food-search-api) | Trouve des aliments par leur nom et en récupère un par son id, avec les nutriments par portion et pour 100 g |
| [`streaming-food-scan`](examples/streaming-food-scan) | Affiche les aliments détectés pendant que le scan tourne encore (server-sent events) |
| [`meal-photo-calorie-api-web-app`](examples/meal-photo-calorie-api-web-app) | Une appli web d'un seul fichier où tu envoies une photo et vois la carte de résultat. La clé reste sur le serveur |
| [`food-logging-api-telegram-bot`](examples/food-logging-api-telegram-bot) | Un bot Telegram qui enregistre un repas à partir d'une photo ou d'un message |
| [`indian-food-nutrition-api`](examples/indian-food-nutrition-api) | Un scan texte d'un repas indien, avec des noms en anglais ou en hindi |
| [`mcp-nutrition-server`](examples/mcp-nutrition-server) | Des fichiers de configuration pour Claude Code, Claude Desktop, Codex et Cursor |

Lance n'importe lequel depuis la racine du dépôt :

```sh
git clone https://github.com/NutriScan-App/food-recognition-nutrition-api && cd food-recognition-nutrition-api
python3 examples/food-recognition-api-python/scan_photo.py
```

## Serveur MCP

Les agents IA peuvent appeler le même scan via le serveur MCP hébergé à l'adresse `https://platform-api.nutriscan.app/mcp`. Il a cinq outils : `analyze_meal`, `get_scan`, `search_foods`, `get_food` et `get_usage`. Dans Claude Code :

```sh
claude mcp add --transport http nutriscan https://platform-api.nutriscan.app/mcp \
  --header "Authorization: Bearer $NUTRISCAN_KEY"
```

Les configurations pour l'appli de bureau Claude, Codex et Cursor sont dans [`examples/mcp-nutrition-server`](examples/mcp-nutrition-server). Le manifeste du registre est [`server.json`](server.json).

## Clients Python et Node.js

Deux petits clients se trouvent dans [`packages/`](packages). Chacun tient en un fichier, sans dépendance. Ils choisissent `image_url` ou `image_base64` à ta place, envoient une clé d'idempotence avec chaque scan pour qu'une nouvelle tentative ne coûte jamais deux fois, et lèvent un seul type d'erreur qui porte le code d'erreur de l'API.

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

Installe celui dont tu as besoin :

```sh
pip install nutriscan      # Python 3.9+
npm install nutriscan      # Node.js 18+
```

## Pour les agents de code

Indique à ton agent [`AGENTS.md`](AGENTS.md) et [`openapi.yaml`](openapi.yaml). Ensemble, ils contiennent l'endpoint, les champs de la requête, le schéma du résultat et chaque code d'erreur, ce qui suffit pour écrire une intégration sans ouvrir de navigateur. La spécification s'importe aussi dans Postman et d'autres outils d'API.

## Tarifs

Les clés de test sont gratuites. Les scans live consomment des crédits prépayés à 0,001 $ chacun. Une photo de repas type consomme environ 65 crédits, soit environ 0,065 $. Les packs commencent à 49 $, les crédits n'expirent jamais et il n'y a pas d'abonnement. Chaque résultat indique son coût exact dans `credits_used`. Les détails sont sur la [page des tarifs](https://nutriscan.app/fr/api/pricing).

## Limites

- Les photos sont en JPEG, PNG ou WebP, jusqu'à 10 Mo. HEIC n'est pas encore pris en charge.
- Un scan peut durer jusqu'à 95 secondes. Règle le timeout de ta requête HTTP sur 100 secondes ou utilise le streaming.
- 60 scans par minute et par compte. Écris à support@nutriscan.app pour en demander plus.
- La recherche d'aliments demande une clé avec le scope `search` et est limitée à 60 appels par minute et par compte. Les clés créées avant le 1er décembre 2026 ne font que des scans.
- Il n'existe pas d'endpoint de code-barres. Pour un aliment emballé, envoie une photo de son tableau nutritionnel.
- Les chiffres sont des estimations pour le suivi alimentaire. Ne les utilise pas pour des décisions médicales.

La liste complète est sur la [page des limites](https://nutriscan.app/fr/api/docs/limits), et chaque code d'erreur est sur la [page des erreurs](https://nutriscan.app/fr/api/docs/errors).

## Ce qui est open source ici

Le code de ce dépôt est sous licence MIT. Copie-le dans ton produit. L'API qu'il appelle est un service hébergé et payant, couvert par les [conditions d'utilisation de NutriScan](https://nutriscan.app/terms-of-use).

Si un exemple a un bug, ouvre une issue. Pour tout ce qui concerne ton compte ou tes scans, écris à support@nutriscan.app.

## Licence

MIT
