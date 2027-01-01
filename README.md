# PitchIQ Lite

What would one result change in a football league? Browse fixtures, search clubs and try a score to see the projected standings. The included season is fictional, with 8 clubs, 12 completed matches and 16 upcoming fixtures. No account or API key is needed for the demo.

## Run locally

Use Python 3.12 and Node.js 24 with npm. On Windows, extract the project, double-click **start.cmd** and open http://127.0.0.1:8000 once the server starts. Internet access is required for dependency installation. Stop with Ctrl+C.

Manual setup in a terminal with your Python environment activated:

```sh
python -m pip install -r requirements.txt
npm ci
npm run build
python -m uvicorn app:app
```

For development, keep the API running and use `npm run dev` in a second terminal. Open the Vite URL for automatic frontend refresh.

## Try it in 30 seconds

1. In Week 4 select Tottenham vs Arsenal. Tottenham start fourth on six points.
2. Enter 3–0 and choose **Update table**. Tottenham rise to first with nine points. The arrows measure changes from the original standings.
3. Reset to restore Arsenal at the top. Search for Arsenal across all seven weeks.

## How it works

React sends requests to FastAPI. SQLite stores one JSON season snapshot so a complete import can replace the dataset in one transaction. Each simulation works on an independent in-memory copy. This keeps the baseline intact and avoids shared edits between visitors.

| Endpoint | Purpose |
| --- | --- |
| GET /api/league | Retrieve matches and the calculated league table |
| POST /api/scenario/13 | Submit a JSON score such as `{"home":3,"away":0}` for demo fixture 13 |
| GET /docs | Interactive FastAPI documentation |

The standings function processes both sides of each result. A win earns three points and a draw earns one. Clubs are sorted by points, goal difference, goals scored and name. The calculation excludes official adjustments and deductions. Only one fixture can be simulated at a time. This is a hypothetical outcome, not a statistical prediction.

## Optional Premier League import

Get a personal token from [football-data.org](https://www.football-data.org/). Review the provider's terms before publishing data. In PowerShell, in the project folder after Windows setup:

```powershell
$env:FOOTBALL_DATA_TOKEN = Read-Host "Enter your football-data.org token"
.venv\Scripts\python.exe app.py
Remove-Item Env:FOOTBALL_DATA_TOKEN
```

Reload the page after import. This is a manual snapshot of the current Premier League season from the [v4 competition API](https://docs.football-data.org/general/v4/competition.html). Only finished games contribute to the baseline. A season without future fixtures has no simulations available. Stop the server and remove the generated pitch.db to return to demo mode. Keep credentials and imported data out of Git.

## Testing

Run `python -m pytest -q`. Tests use temporary databases and sample provider records. They check points, tie-breaks, rejected scores, missing fixtures and that scenarios never modify the season. The GitHub Actions workflow runs these tests and builds the frontend on each push and pull request.
