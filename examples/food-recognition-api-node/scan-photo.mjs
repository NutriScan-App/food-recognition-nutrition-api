// Scan a meal photo with the NutriScan API and print the dish, NutriScore and nutrients.
// Usage: node scan-photo.mjs [photo path or https URL]
import { readFileSync } from "node:fs";

const API = "https://platform-api.nutriscan.app/v1/scans";
const SAMPLE = "https://nutriscan.app/images/api/grilled-chicken-grain-plate.webp";

const key = process.env.NUTRISCAN_KEY;
if (!key) {
  console.error("Set NUTRISCAN_KEY first. Get a free test key at https://platform.nutriscan.app");
  process.exit(1);
}

const photo = process.argv[2] ?? SAMPLE;
const body = { type: "meal" };
if (photo.startsWith("https://")) body.image_url = photo;
else body.image_base64 = readFileSync(photo).toString("base64");

const resp = await fetch(API, {
  method: "POST",
  headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
  body: JSON.stringify(body),
  signal: AbortSignal.timeout(100_000), // a scan can take up to 95 seconds
});
const scan = await resp.json().catch(() => ({}));
if (!resp.ok) {
  console.error(`Error ${resp.status} ${scan.error?.code}: ${scan.error?.message}`);
  process.exit(1);
}

const { meal, items } = scan;
const t = meal.totals;
console.log(`${meal.name}`);
console.log(`NutriScore ${meal.nutri_score}: ${meal.nutri_score_reason}`);
console.log(`Total: ${t.calories} kcal, protein ${t.protein_g} g, carbs ${t.carbs_g} g, fat ${t.fat_g} g`);
console.log("");
for (const item of items) {
  console.log(
    `${item.name.padEnd(30)} ${item.portion.display.padEnd(16)} ${String(item.calories).padStart(6)} kcal  ${item.source}`,
  );
}
if (scan.test_mode) console.log("\n(test key: this is the fixed sample result)");
