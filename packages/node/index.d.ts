// Types for the NutriScan API client. Fields follow https://nutriscan.app/api/docs/result

export interface ClientOptions {
  /** Defaults to process.env.NUTRISCAN_KEY. */
  apiKey?: string;
  /** Default "https://platform-api.nutriscan.app". */
  baseUrl?: string;
  /** Milliseconds per request. Default 100000. Streams use at least 150000. */
  timeout?: number;
  /** Retries for 429, 500, 503, 409 idempotency_in_progress and network errors. Default 2. */
  maxRetries?: number;
}

export interface ScanContext {
  meal_time?: string;
  food_type?: string;
  cooking_method?: string[];
  oil_quantity?: string;
  consumed_quantity?: string;
  location?: string;
  goal?: string;
  food_preferences?: string;
  [key: string]: unknown;
}

export type ScanType = "meal" | "label" | "text";

export interface ScanOptions {
  /** A file path, an https:// URL, a Buffer or a Uint8Array. Pass this or text. */
  image?: string | Uint8Array;
  /** A description, up to 2,000 characters. Pass this or image. */
  text?: string;
  /** Defaults to "text" with text and "meal" with an image. */
  type?: ScanType;
  /** Default "en". */
  language?: string;
  context?: ScanContext;
  /** Defaults to a random UUID. Retries reuse it. */
  idempotencyKey?: string;
}

export interface Nutrients {
  calories: number;
  protein_g: number;
  carbs_g: number;
  fat_g: number;
  fiber_g: number;
  sugar_g: number;
  saturated_fat_g: number;
  trans_fat_g: number;
  /** 13 micronutrients keyed by name with the unit in the key, such as sodium_mg. */
  micros: Record<string, number>;
}

export interface Portion {
  value: number | null;
  unit: string | null;
  display: string;
}

export interface Item extends Nutrients {
  name: string;
  portion: Portion;
  grams: number | null;
  source: "food_db" | "web" | "estimate";
}

export interface Meal {
  name: string;
  nutri_score: "A" | "B" | "C" | "D" | "E";
  nutri_score_reason: string;
  totals: Nutrients;
}

export interface ScanResult {
  id: string;
  status: "succeeded";
  engine_version: string;
  language: string;
  meal: Meal;
  items: Item[];
  credits_used: number;
  /** Live results only. */
  usage?: { credits_left: number };
  /** true when the result came from a test key. */
  test_mode?: boolean;
}

export interface Usage {
  credits_left: number;
  credits_balance: number;
  credits_held: number;
  credits_purchased: number;
  credits_used: number;
  scans_charged: number;
  can_scan: boolean;
  /** Returned by the API, not listed in the limits page. */
  min_credits_to_scan?: number;
}

/** Calories are always present. Any other nutrient is null when it is not known: never treat null as 0. */
export interface FoodNutrients {
  calories: number;
  protein_g: number | null;
  carbs_g: number | null;
  fat_g: number | null;
  fiber_g: number | null;
  sugar_g: number | null;
  saturated_fat_g: number | null;
  trans_fat_g: number | null;
  micros: Record<string, number | null>;
}

/** Fields follow https://nutriscan.app/api/docs/foods */
export interface Food {
  /** Starts with fd_ or cr_. Store it whole. */
  id: string;
  name: string;
  serving: { label: string; grams: number };
  per_serving: FoodNutrients;
  per_100g: FoodNutrients;
  portions: { unit: string; grams: number }[];
}

export interface FoodUsage {
  credits_charged: number;
  credits_left: number;
}

export interface FoodSearchOptions {
  /** 1 to 20. Default 10. */
  limit?: number;
  /** A two-letter code or a country name. Without it the values are global. */
  country?: string;
}

export interface FoodSearchResult {
  query: string;
  country: string | null;
  results: Food[];
  usage: FoodUsage;
  engine_version: string;
  test_mode?: boolean;
}

export interface FoodResult extends Food {
  usage: FoodUsage;
  engine_version: string;
  test_mode?: boolean;
}

export type StreamEvent =
  | { event: "scan.started"; data: { id: string; status: "processing"; engine_version?: string } }
  | { event: "items.detected"; data: { id: string; dish_name: string; items: { name: string; portion: string }[] } }
  | { event: "scan.completed"; data: ScanResult };

export class NutriScanError extends Error {
  status: number | null;
  code: string | null;
  /** Seconds from the Retry-After header, or null. */
  retryAfter: number | null;
}

export class NutriScan {
  constructor(options?: ClientOptions);
  scan(options: ScanOptions): Promise<ScanResult>;
  /** Yields scan.started, items.detected and scan.completed. An error event throws NutriScanError. */
  stream(options: ScanOptions): AsyncGenerator<StreamEvent, void, undefined>;
  getScan(id: string): Promise<ScanResult>;
  /** 3 credits per answered search with a live key. The key needs the search scope. */
  searchFoods(query: string, options?: FoodSearchOptions): Promise<FoodSearchResult>;
  /** 1 credit with a live key. */
  getFood(id: string): Promise<FoodResult>;
  usage(): Promise<Usage>;
}

export default NutriScan;
