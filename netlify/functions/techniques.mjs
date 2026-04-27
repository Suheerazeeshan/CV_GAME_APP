/**
 * Mirrors Flask GET /api/techniques.
 * techniques.json is copied into this folder by Netlify build command (see netlify.toml).
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const __dirname = dirname(fileURLToPath(import.meta.url));

export async function handler() {
  let techniques;
  try {
    const raw = readFileSync(join(__dirname, "techniques.json"), "utf8");
    techniques = JSON.parse(raw);
  } catch {
    techniques = [];
  }
  return {
    statusCode: 200,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": "*",
    },
    body: JSON.stringify({
      project: "Gesture Ping-Pong",
      techniques,
      deployment: "netlify-functions",
    }),
  };
}
