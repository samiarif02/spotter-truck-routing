// Small pass-through to Open-Meteo. The API server on Render shares its outbound
// IP with many other apps and Open-Meteo throttles it, so forecast requests can go
// through Vercel instead. Only one host is ever contacted.
const UPSTREAM = "https://api.open-meteo.com/v1/forecast";
const ALLOWED_PARAMS = [
  "latitude",
  "longitude",
  "hourly",
  "wind_speed_unit",
  "precipitation_unit",
  "timezone",
  "start_hour",
  "end_hour",
];

export default async function handler(req, res) {
  if (req.method !== "GET") {
    res.setHeader("Allow", "GET");
    return res.status(405).json({ error: true, reason: "Only GET is supported" });
  }

  const incoming = new URL(req.url, "http://localhost").searchParams;
  const params = new URLSearchParams();
  for (const name of ALLOWED_PARAMS) {
    if (incoming.has(name)) params.set(name, incoming.get(name));
  }

  try {
    const upstream = await fetch(`${UPSTREAM}?${params}`, {
      headers: { Accept: "application/json" },
      signal: AbortSignal.timeout(15000),
    });
    const body = await upstream.text();
    res.setHeader("Content-Type", upstream.headers.get("content-type") ?? "application/json");
    if (upstream.ok) res.setHeader("Cache-Control", "public, s-maxage=600");
    return res.status(upstream.status).send(body);
  } catch {
    return res.status(502).json({ error: true, reason: "Could not reach Open-Meteo" });
  }
}
