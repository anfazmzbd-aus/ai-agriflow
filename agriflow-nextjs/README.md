# AgriFlow dashboard operator guide

## Local dashboard quick start

Begin in the repository root of a checkout containing Sprint 4 (Task 4.4
baseline 167a62fdb7094f4e633d95236e1631e2826478b8 or later), not the v0.2.0
tag. Install Python 3.13, uv, and Node 24 with npm. No API key, dotenv file
or external agricultural service is needed for the briefing. These commands
use this checkout's Python environment and committed frontend lockfile.

In Windows PowerShell, from the repository root:

```powershell
uv sync --locked --python 3.13
Set-Location -LiteralPath '.\agriflow-nextjs'
npm.cmd ci
npm.cmd run build
node node_modules/next/dist/bin/next start --hostname 127.0.0.1 --port 3043
```

Leave that terminal running. Open <http://127.0.0.1:3043/dashboard> and select
**Run fictional briefing** in the **Dry-spell briefing demo** panel. No demo
request runs on page load. One activation sends one empty POST to
`/api/demo/dry-spell`; repeated activation is disabled while pending.
The returned text is:

```text
AgriFlow DEMO — fictional Sri Lankan dry-spell briefing
Site: Fictional dry-zone plot, Sri Lanka
Rainfall (fictional, last 7 days): 5.0 mm
Soil moisture (fictional): 18.0%
Summary: Both inputs are synthetic; this briefing demonstrates workflow composition.
This is a reference demonstration, not a forecast or farming recommendation.
```

Use **Ctrl+C** in the terminal to stop the server. Port 3043 must be free.
The endpoint admits one run per Node process; overlapping requests report
busy. Timeout and other failures restore the same button for an explicit
user retry. This local demo has no authentication or public-service hardening.
It uses synthetic readings, never live weather, classifications or advice.

## Repeatable checks

See [Sprint 4 verification guide on GitHub](https://github.com/anfazmzbd-aus/ai-agriflow/blob/62118195f6eb454ea7e664e9c46035b201164c93/docs/handoff/VERIFICATION.md)
for locked Chromium installation, runner tests, typecheck, build and browser
tests. Playwright owns a separate production server on free loopback port
3144, with retries disabled; do not start a manual server on that port.

## Optional chat proxy (separate from the briefing)

Set `AGRIFLOW_API_BASE_URL=http://127.0.0.1:8000` in `.env.local`, and optionally `AGRIFLOW_CHAT_PATH=/api/v1/chat`. The Next.js server will POST to this upstream endpoint. **The current capstone's API route is not verified; implement or adapt the contract below.** The browser never sends the private token directly to the backend.

### POST /api/v1/chat request

```json
{"message":"What should I consider before planting paddy?","crop":"Paddy","location":"Kurunegala","session_id":"optional"}
```

### Expected backend response

```json
{"answer":"Check verified local weather and field conditions before planting.","sources":[{"title":"Agriculture advisory","url":"https://example.org/advisory"}],"confidence":"requires verification"}
```

The proxy adds `mode:"live"` only when the backend responds successfully with a valid `answer`. Without `AGRIFLOW_API_BASE_URL`, a clear non-generative offline demo response is returned. If the configured API fails, the UI shows an error rather than silently presenting fabricated live results. URLs in returned sources are linked only if HTTPS. The proxy uses a 15-second timeout and avoids caching results.

## Deployment boundary

This Node-hosted app includes server routes and is not a static export.
The local Python environment must exist at the repository root. The fictional
briefing does not require the optional chat backend. Production deployment,
authentication, quotas and real validated data require separate work.


- Keep `.env.local` uncommitted. Put any service tokens in server-side environment variables.
- Protect API endpoints with authentication, authorization, quotas and abuse protections before public deployment. This starter is **not** a complete production backend.
- Use a real farmer/field data model, verified weather and market sources, proper source attribution and domain expert review before piloting real recommendations.
- Implement audit logging, privacy consent, input validation, backend authentication and structured error handling before public launch.
- Asset artwork is original CSS/SVG. Fonts fall back to system fonts and require no external download.
- Host on a Node-compatible Next.js platform; this app includes server-side routes and is **not** a static export.
