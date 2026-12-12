# Weather-Aware Truck Routing

A small React + Django app that helps a truck driver pick the safest of three routes. You
enter an origin, a destination, a departure time and the load weight. The app fetches three
route options, checks the forecast every 10, 25 or 50 miles at the time the truck will
actually be there, scores each checkpoint with the risk rules from the brief, and recommends
a route. The map shows the routes, the checkpoints and a weather heatmap along the corridor
with a 0 to 48 hour slider.

Everything runs on free APIs without keys: OSRM for routing, Open-Meteo for weather, Photon
for place search and OpenStreetMap tiles for the map.

## Running it locally

You need Python 3.12 and Node 22 or newer.

Backend (Django + DRF), from `backend/`:

```bash
python3.12 -m venv .venv          # or: uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python manage.py runserver        # http://127.0.0.1:8000
```

Frontend (Vite + React + TypeScript), from `frontend/`:

```bash
npm install
npm run dev                       # http://localhost:5173, proxies /api to port 8000
```

Tests and checks:

```bash
cd backend && pytest && ruff check .
cd frontend && npm test && npm run lint && npm run build
```

There is no database. Every plan is built from the routing and weather APIs on request.

## Environment variables

Backend, all optional in development:

- `DJANGO_DEBUG` - `true` by default. Set to `false` in production.
- `DJANGO_SECRET_KEY` - required when debug is off.
- `DJANGO_ALLOWED_HOSTS` - comma separated, default `localhost,127.0.0.1`.
- `CORS_ALLOWED_ORIGINS` - comma separated origins of the frontend, default the Vite dev server.
- `DJANGO_SSL_REDIRECT` - `true` by default when debug is off.
- `OPEN_METEO_API_KEY` - a paid Open-Meteo key. Without it the free endpoint is used.
- `OPEN_METEO_PROXY_URL` - optional URL of the forecast proxy (`frontend/api/forecast.js`, for
  example `https://<your-frontend>.vercel.app/api/forecast`). It is tried first and Open-Meteo
  directly is the fallback. Useful on shared hosting IPs that Open-Meteo rate limits.
- `ROUTING_USER_AGENT` - User-Agent sent to the public APIs.

Frontend:

- `VITE_API_URL` - base URL of the API, for example `https://truck-routing-api.onrender.com`.
  Leave it empty locally.

`render.yaml` describes the API service (gunicorn + WhiteNoise) and `frontend/vercel.json`
the static frontend.

## How it works

The backend code lives in `backend/routing/`. Each step is a small module:

- `osrm.py` gets the routes, `checkpoints.py` samples them, `weather.py` fetches forecasts,
  `risk.py` holds the rules, `corridor.py` builds the heatmap grid, `planner.py` puts it
  together and ranks the routes.

### Three routes

I ask OSRM for alternatives first. It often returns only one or two, so I then route through
a via point pushed sideways from the middle of the fastest route (15% and 30% of the
straight-line distance, on each side). A detour is kept only if less than 85% of it runs on
roads I already have and it takes at most 1.5x the fastest time. If that still leaves fewer
than three, I accept the quickest remaining detour up to 2x, because mountains and
coastlines (Los Angeles to Las Vegas, Seattle to Portland) often have nothing closer. I
checked this on about ten city pairs and all of them came back with three distinct routes.

### Checkpoints and arrival times

Checkpoints sit at mile 0, then every N miles, plus the destination. The arrival time at each
one comes from OSRM's per-segment durations, scaled so they add up to the route duration
(the annotations leave out turn penalties).

OSRM's public server only has a car profile, which drives at the posted limit, up to 80 mph
on some western interstates. Most fleets govern trucks around 65 mph, so I never let a
segment be faster than 65 mph. Driving time and ETAs use these slower times. I don't add
rest breaks; when a trip is over the 11-hour driving limit the app says so.

### Weather

For each checkpoint I take the Open-Meteo hourly forecast (`wind_speed_10m`, `rain`,
`snowfall`, in mph and inches) and use the hour nearest to the ETA. I chose the nearest hour
over interpolating so the numbers in a checkpoint popup are exactly what the forecast says.
Locations are rounded to 0.01 degrees (about 1 km), requested 100 at a time, and cached for
30 minutes per location. The forecast window starts at midnight UTC on the departure day,
so different departure times on the same day reuse the cache.

### Risk rules

A checkpoint's risk is the worst of its wind, rain and snow levels, with the load rules
applied to wind. Some readings of the table I had to choose:

- The rain and snow ranges share their edges (0.10-0.25, 0.25-0.50). I treat each edge as
  the start of the higher band, so 0.25 in/hr of rain is High. The top edge is the
  exception: the table says No Travel is "> 1.00", so exactly 1.00 is still Severe
  (and 3.0 in/hr of snow is Severe).
- Wind bands are whole numbers in the table ("45-54"), so I read them as ranges up to the
  next threshold: 54.9 mph is Severe, 55 mph is No Travel.
- Load rules: 45-54 mph with more than 30,000 lb becomes No Travel, 35-44 mph with more than
  40,000 lb becomes Severe. Exactly 30,000 or 40,000 lb does not trigger them.

### Ranking

Each checkpoint stands for the stretch of road closer to it than to its neighbours (half an
interval each side), so the miles per risk level add up to the route length. Routes are then
compared in this order:

1. Fewest No Travel miles. The brief doesn't list this, but a route the truck shouldn't
   drive at all can't win just because another route has a few Severe miles.
2. Fewest Severe miles.
3. Fewest High miles.
4. Lowest average risk, where Low = 0 and No Travel = 4, weighted by miles. Differences under
   0.1 count as a tie. Without that, a route hours longer could win just by spreading the
   same bad stretch over more miles and lowering its average.
5. Shortest driving time.

The panel explains the decision against each other route using the first criterion that
differs, for example "0 Severe miles vs 25 on Route B".

### Heatmap and slider

The plan response includes a grid of cells along all three routes (about 25 cells along the
longest route and three across, from 0.25 to 1 degree). Each cell carries 49 hourly values,
from the departure hour to 48 hours later, for wind, rain, snow and the risk level with the
load rules applied. The slider never calls the server. The cells are Leaflet rectangles on
their own canvas, created once per plan, and moving the slider only restyles them. A CSS
blur on that canvas turns the grid into a heatmap. The truck marker shows where the selected
route's truck would be at the slider time. You can switch the heatmap between risk, wind,
rain and snow, and click any cell for its values.

## API

- `POST /api/plan/`

  ```json
  {
    "origin": { "lat": 39.7392, "lon": -104.9903, "label": "Denver, Colorado, US" },
    "destination": { "lat": 40.7608, "lon": -111.891, "label": "Salt Lake City, Utah, US" },
    "departure": "2026-12-11T15:00:00Z",
    "load_weight_lb": 35000,
    "interval_miles": 25
  }
  ```

  Returns the routes (geometry, checkpoints, miles per risk level, average risk), the
  recommended route with reasons, warnings and the corridor grid. Bad input gets a 400 with
  field errors: the load must be 0-80,000 lb, the interval 10, 25 or 50, and departure from
  an hour ago to 7 days ahead. 422 means no drivable route; 502 means an upstream API failed
  or rate limited the request.

- `GET /api/geocode/?q=Denver` - place suggestions from Photon, limited to North America.
- `GET /api/health/`

## API choices and their limits

- **OSRM public demo server**: free and fast, but it is a car profile, so it knows nothing
  about truck restrictions (low bridges, weight limits, hazmat). Its usage policy asks for
  light use, so route responses are cached for 6 hours. In production I'd use a truck-aware
  router (HERE, GraphHopper, or OSRM self-hosted with a truck profile).
- **Open-Meteo**: free for non-commercial use, about 600 location lookups a minute and
  10,000 a day. Every location counts, and a new plan needs roughly 100 to 400, so a burst of
  new trips can hit the minute limit; the app then says to try again in a minute. Repeated
  trips come from the cache. Wind is the sustained 10 m wind, not gusts.
- **Photon**: good for search-as-you-type. I didn't add Nominatim as a fallback because its
  usage policy doesn't allow autocomplete.
- The cache is Django's in-process memory cache, which is why the Render config runs one
  gunicorn worker with threads.
- Times are shown in the browser's time zone.

## What I'd do with more time

- Add hours-of-service rest breaks to the ETAs, so long trips line up with the real weather.
- Use wind gusts, visibility and freezing rain, which matter a lot for high-profile trucks.
- Precompute a national forecast grid every hour instead of fetching weather per request.
  That removes the rate limit problem and makes plans faster.
- Suggest a better departure time by re-scoring the routes for the next few hours.
- Redis for the cache, and a Playwright test that drives the whole flow in a browser.
