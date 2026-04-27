/** Mirrors Flask GET /api/health for Netlify deployment. */
export async function handler() {
  return {
    statusCode: 200,
    headers: {
      "Content-Type": "application/json",
      "Access-Control-Allow-Origin": "*",
    },
    body: JSON.stringify({
      status: "ok",
      game: "gesture-pong",
      hint: "Run python gesture_pong.py on your machine for the live webcam + Pygame game.",
      deployment: "netlify-functions",
    }),
  };
}
