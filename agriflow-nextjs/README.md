# AgriFlow dashboard operator guide

## Local dashboard quick start

Begin in the repository root of the Sprint 5 pilot checkout or its extracted
source distribution. The published v0.3.0 tag contains only the default scenario. Install Python 3.13, uv, and Node 24 with npm. No API key, dotenv file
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
request runs on page load. The default selection sends one empty POST to
`/api/demo/dry-spell`; alternate uses `?scenario=alternate`. Loading or changing
the selector sends no request and changing it clears prior output. The selector
and repeated activation are disabled while pending.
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

## Owner demo: two fictional scenarios

1. Start the server with the commands above and open `/dashboard`.
2. Leave **Default fictional plot** selected and activate **Run fictional briefing**.
   Check the fictional dry-zone site, **5.0 mm / last 7 days** and **18.0%**.
3. Select **Alternate fictional plot**. The old result clears; no run starts yet.
4. Activate the same button. Check **Fictional alternate plot, Sri Lanka**,
   **12.5 mm / last 3 days** and **42.0%**. Heading, summary and disclaimer remain.
5. Switch back to default and run again. Each run is explicit; failures allow retry.

Both readings come through the existing Python provider/tool/briefing workflow.
The endpoint also accepts `?scenario=default`, mapped to the no-argument bridge.
Unknown, blank, duplicate or extra query parameters and every nonempty POST body
(including whitespace and `{}`) return 400 before execution. GET remains 405.

From the repository root, inspect the same JSON bridge directly:

```powershell
.\.venv\Scripts\python.exe -m apps.agriflow.browser_demo
.\.venv\Scripts\python.exe -m apps.agriflow.browser_demo --scenario alternate
```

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

## Colombo historical precipitation

The separate offline historical report shows seven NOAA record dates,
coverage 7/7 and **114.1 mm** for CEM00043466, COLOMBO, 2020-01-01–07.
It executes validation and aggregation in real LangGraph nodes. See [operator walkthrough](../docs/tutorials/colombo-history.md) for exact rows, commands, quality rules, NODD CC0 attribution and the
unresolved older CDO notice discrepancy. Both fictional scenarios remain.
This is later source work; the published v0.3.0 release remains unchanged.

## Ask AgriFlow

The offline question control selects existing historical/default/alternate
workflows and shows its decision and reason. Ambiguous or unsupported questions
return no domain result. See the [exact owner questions and boundaries](../docs/tutorials/question-selection.md).
Direct controls and original sample data remain available.
