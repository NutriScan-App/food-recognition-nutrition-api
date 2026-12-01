<div align="center">

<h1>API de reconocimiento de alimentos y nutrición</h1>

<p><b>Envía la foto de una comida, una etiqueta nutricional o una línea de texto. Recibe calorías, macronutrientes, 21 nutrientes por alimento y un NutriScore, en JSON.</b><br>
Ejemplos ejecutables de la API de NutriScan en curl, Python y Node.js, con un servidor MCP para agentes de IA.</p>

<p>
<a href="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml"><img alt="Pruebas" src="https://github.com/NutriScan-App/food-recognition-nutrition-api/actions/workflows/test.yml/badge.svg"></a>
<img alt="Python 3.9 o superior" src="https://img.shields.io/badge/python-3.9%2B-3776AB?logo=python&logoColor=white">
<img alt="Node.js 18 o superior" src="https://img.shields.io/badge/node-18%2B-5FA04E?logo=nodedotjs&logoColor=white">
<img alt="Sin dependencias" src="https://img.shields.io/badge/dependencies-none-2ea44f">
<a href="examples/mcp-nutrition-server"><img alt="Servidor MCP" src="https://img.shields.io/badge/MCP-server-d97757"></a>
<a href="LICENSE"><img alt="Licencia MIT" src="https://img.shields.io/badge/license-MIT-blue"></a>
</p>

<p><a href="#pruébalo">Pruébalo</a> · <a href="#ejemplos">Ejemplos</a> · <a href="#servidor-mcp">Servidor MCP</a> · <a href="#clientes-de-python-y-nodejs">Clientes</a> · <a href="https://nutriscan.app/es/api/docs/">Documentación de la API</a></p>

<p><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a> · <a href="README.fr.md">Français</a> · <b>Español</b></p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/hero-dark.webp">
  <img alt="La foto de un plato de pollo a la plancha con quinoa y brócoli, y el resultado como podría mostrarlo una app: NutriScore A, 501 kcal, 57,1 g de proteínas, 45,4 g de carbohidratos, 9,3 g de grasas, y una línea por alimento con su porción y sus calorías" src="docs/hero-light.webp" width="520">
</picture>

<sub>Un ejemplo de resultado para este plato, mostrado como podría verlo tu app.</sub>

</div>

<br>

La API de NutriScan es el motor del escaneo de comidas de la [app de NutriScan](https://nutriscan.app/es/) (más de 150.000 descargas, valorada con 4,6), abierto como un único endpoint HTTPS. Envías una foto o una frase. La respuesta nombra el plato, lista cada alimento con su porción y devuelve calorías, macronutrientes, 13 micronutrientes y una nota NutriScore de la A a la E.

Este repositorio reúne ejemplos que puedes ejecutar en un minuto con una clave de test gratuita. La documentación escrita está en [nutriscan.app/es/api/docs](https://nutriscan.app/es/api/docs/).

## Pruébalo

Inicia sesión en [platform.nutriscan.app](https://platform.nutriscan.app) con tu correo y copia una clave de test. No cuesta nada.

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

Es una respuesta real, acortada. La completa tiene 13 campos en `micros` y 3 entradas en `items`. Una clave de test no mira tu foto. Devuelve este resultado de muestra fijo (un envase de yogur griego en los escaneos `label`) y no gasta créditos. El JSON tiene el mismo formato que un escaneo live, así que puedes construir tu parser y tus pantallas antes de pagar nada.

## Tres entradas, un solo endpoint

Todo va a `POST /v1/scans`. El campo `type` elige la entrada, y las tres devuelven el mismo JSON.

| Envías | `type` | Qué devuelve | Ejemplo |
| --- | --- | --- | --- |
| La foto de un plato, un bol o una caja para llevar | `meal` | El plato, cada alimento con una porción estimada, y los nutrientes por alimento y de toda la comida | [Python](examples/food-recognition-api-python), [Node.js](examples/food-recognition-api-node) |
| La foto de la tabla nutricional de un envase | `label` | La tabla en JSON, por envase o por ración | [OCR de etiquetas](examples/nutrition-label-ocr-api) |
| Una frase como "2 huevos y una rebanada de pan tostado" | `text` | Calorías y nutrientes de lo que describe la frase | [De texto a macros](examples/calorie-api-text-to-macros) |

Cada resultado incluye 21 nutrientes para la comida y para cada alimento (calorías, 7 campos de macronutrientes, 13 micronutrientes), un NutriScore con un motivo de una frase y nombres en uno de 12 idiomas.

## Búsqueda de alimentos

`GET /v1/foods/search?q=apple` busca alimentos por nombre, y `GET /v1/foods/{id}` devuelve un alimento por su id. Cada alimento tiene una ración, nutrientes por ración y por 100 g, y sus unidades de porción. Una búsqueda cuesta 3 créditos y una consulta 1; una clave de prueba es gratis y conoce tres alimentos de ejemplo. La clave necesita el scope `search`.

```sh
curl "https://platform-api.nutriscan.app/v1/foods/search?q=apple&limit=5" \
  -H "Authorization: Bearer $NUTRISCAN_KEY"
```

Ejemplo: [`food-search-api`](examples/food-search-api). Referencia: [documentación de la búsqueda de alimentos](https://nutriscan.app/es/api/docs/foods).

## Ejemplos

Cada carpeta es un programa pequeño sin dependencias. Copia el archivo que necesites.

| Carpeta | Qué hace |
| --- | --- |
| [`food-recognition-api-python`](examples/food-recognition-api-python) | Escanea una foto del disco o de una URL e imprime el plato, el NutriScore y una línea por alimento |
| [`food-recognition-api-node`](examples/food-recognition-api-node) | Lo mismo en Node.js con el `fetch` incluido |
| [`nutrition-label-ocr-api`](examples/nutrition-label-ocr-api) | Lee la tabla nutricional de la foto de un envase y la imprime como tabla o como JSON |
| [`calorie-api-text-to-macros`](examples/calorie-api-text-to-macros) | Convierte una comida escrita en calorías y macronutrientes, con reintentos seguros |
| [`food-search-api`](examples/food-search-api) | Busca alimentos por nombre y recupera uno por su id, con nutrientes por ración y por 100 g |
| [`streaming-food-scan`](examples/streaming-food-scan) | Muestra los alimentos detectados mientras el escaneo sigue en marcha (server-sent events) |
| [`meal-photo-calorie-api-web-app`](examples/meal-photo-calorie-api-web-app) | Una app web de un solo archivo donde subes una foto y ves la tarjeta de resultado. La clave se queda en el servidor |
| [`food-logging-api-telegram-bot`](examples/food-logging-api-telegram-bot) | Un bot de Telegram que registra una comida a partir de una foto o de un mensaje |
| [`indian-food-nutrition-api`](examples/indian-food-nutrition-api) | Un escaneo de texto de una comida india, con nombres en inglés o en hindi |
| [`mcp-nutrition-server`](examples/mcp-nutrition-server) | Archivos de configuración para Claude Code, Claude Desktop, Codex y Cursor |

Ejecuta cualquiera desde la raíz del repositorio:

```sh
git clone https://github.com/NutriScan-App/food-recognition-nutrition-api && cd food-recognition-nutrition-api
python3 examples/food-recognition-api-python/scan_photo.py
```

## Servidor MCP

Los agentes de IA pueden hacer el mismo escaneo a través del servidor MCP alojado en `https://platform-api.nutriscan.app/mcp`. Tiene cinco herramientas: `analyze_meal`, `get_scan`, `search_foods`, `get_food` y `get_usage`. En Claude Code:

```sh
claude mcp add --transport http nutriscan https://platform-api.nutriscan.app/mcp \
  --header "Authorization: Bearer $NUTRISCAN_KEY"
```

Las configuraciones para la app de escritorio de Claude, Codex y Cursor están en [`examples/mcp-nutrition-server`](examples/mcp-nutrition-server). El manifiesto del registro es [`server.json`](server.json).

## Clientes de Python y Node.js

Dos clientes pequeños viven en [`packages/`](packages). Cada uno es un solo archivo sin dependencias. Eligen `image_url` o `image_base64` por ti, envían una clave de idempotencia con cada escaneo para que un reintento nunca se cobre dos veces, y lanzan un único tipo de error que lleva el código de error de la API.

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

Instala el que necesites:

```sh
pip install nutriscan      # Python 3.9+
npm install nutriscan      # Node.js 18+
```

## Para agentes de programación

Dirige a tu agente a [`AGENTS.md`](AGENTS.md) y [`openapi.yaml`](openapi.yaml). Entre los dos reúnen el endpoint, los campos de la petición, el esquema del resultado y todos los códigos de error, lo suficiente para escribir una integración sin abrir un navegador. La especificación también se puede importar en Postman y en otras herramientas de API.

## Precios

Las claves de test son gratuitas. Los escaneos live usan créditos de prepago a 0,001 $ cada uno. Una foto de comida típica usa unos 65 créditos, es decir, unos 0,065 $. Los paquetes empiezan en 49 $, los créditos nunca caducan y no hay suscripción. Cada resultado indica su coste exacto en `credits_used`. Los detalles están en la [página de precios](https://nutriscan.app/es/api/pricing).

## Límites

- Las fotos son JPEG, PNG o WebP, de hasta 10 MB. HEIC todavía no es compatible.
- Un escaneo puede tardar hasta 95 segundos. Fija el timeout HTTP en 100 segundos o usa streaming.
- 60 escaneos por minuto y cuenta. Escribe a support@nutriscan.app si necesitas más.
- La búsqueda de alimentos necesita una clave con el scope `search` y está limitada a 60 llamadas por minuto y cuenta. Las claves creadas antes del 1 de diciembre de 2026 solo escanean.
- No hay endpoint de código de barras. Para un alimento envasado, envía una foto de su tabla nutricional.
- Las cifras son estimaciones para registrar comidas. No las uses para decisiones médicas.

La lista completa está en la [página de límites](https://nutriscan.app/es/api/docs/limits), y todos los códigos de error están en la [página de errores](https://nutriscan.app/es/api/docs/errors).

## Qué es de código abierto aquí

El código de este repositorio tiene licencia MIT. Cópialo en tu producto. La API a la que llama es un servicio alojado y de pago, regulado por los [términos de NutriScan](https://nutriscan.app/terms-of-use).

Si un ejemplo tiene un error, abre una issue. Para cualquier asunto sobre tu cuenta o tus escaneos, escribe a support@nutriscan.app.

## Licencia

MIT
