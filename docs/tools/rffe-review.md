# RFFE reviewed-result interchange (IMP-015)

**Offline review candidate only. The package makes no live requests; not qualified for engineering design, service automation or promotion.** See [issue #6](https://github.com/phantom-branch/improvement-opportunities/issues/6) and [qualification record](../work/issue-6-rffe-qualification.md).

## What it does

Use existing Ryan Tools for batch retrieval **only after** its transport, service permissions and capture contract are qualified. This package checks the request exported by [PR #5](https://github.com/phantom-branch/improvement-opportunities/pull/5), prepares a local evidence template, validates native CSV flow quantiles, optionally replays the approved pinned Ryan parser against retained raw HTML (required for non-synthetic data), and exports a separately reviewable comparison CSV. It does not implement ARR's statistical model, delineate catchments, transform GIS, call a service, retry requests or replace Ryan's parser/downloader.

The current Ryan script sends an HTTP POST, does not capture adequate failure metadata and may return success with no result rows. **Do not use the current unmodified downloader for live data.** The checked-in successful receipt is synthetic. A separate private proposed enhancement to the existing standalone client passed synthetic capture and local HTTPS tests (see the [qualification record](../work/issue-6-rffe-qualification.md#proposed-existing-client-transport-remediation--private-review)); it has not been approved, deployed or tested against RFFE. No derivative code is distributed here. A future approved transport revision must be requalified and its pin updated; never change the receipt to claim a different run.

## Quick start — entirely offline

From an approved disposable checkout/environment with Python 3.11–3.15:

```powershell
python -m pip install -e ".[dev]"
python -m improvement_opportunities.rffe_review --help
python -m improvement_opportunities.rffe_review check-handoff --handoff tests/fixtures/rffe-review/handoff
python -m improvement_opportunities.rffe_review prepare --handoff tests/fixtures/rffe-review/handoff --output local/prepared_01
python -m improvement_opportunities.rffe_review review --handoff tests/fixtures/rffe-review/handoff --capture tests/fixtures/rffe-review/capture --output local/review_01
```

Expect one candidate, six rows, and a `RAW_REPLAY_NOT_RUN` warning. Outputs are created in a **new** folder; do not reuse an output path. Source-only alternative in PowerShell: `$env:PYTHONPATH = (Resolve-Path ./src).Path`; bash: `export PYTHONPATH="$PWD/src"`. No core runtime dependencies. For the optional native-parser replay you need approved local pandas, requests and loguru installations.

Use the actual inspected script from the Ryan checkout at commit `575409ad2a3f0be69ebdd052b54b8fd4aeec2480` (blob `2e88fbf91449cce41e0da98823e42a968d71e341`):

```powershell
python -m improvement_opportunities.rffe_review review --handoff tests/fixtures/rffe-review/handoff --capture tests/fixtures/rffe-review/capture --output local/replay_01 --ryan-script "C:/approved/ryan-tools/ryan-scripts/hydrology-python/RFFE_Only_v6_standalone.py"
```

Replace the example path with the approved local copy. The tool verifies the exact source Git blob (standard CRLF-to-LF checkout normalization), loads it and invokes only `Catchment.parse`. No fetch or process entry point is used. Do not pass untrusted source files. Replay converts native values to the explicit mapped units and requires exact numeric equality for all mapped events; a differing native CSV or malformed source is rejected. The real script is not included or distributed. The synthetic fixture columns remain invented. A separate single authorised public UI benchmark on 2026-12-03 verified the observed 2016 v1 event-label mapping below, not the automated transport or the full raw HTTP capture.

## Workflow on approved local data — pending live qualification

1. Use a reviewed contributing catchment polygon, snapped outlet and geometric centroid, not an AOI or incremental reach. Use a suitable projected/equal-area CRS for area (m² / 1,000,000 = km²); record area method, source CRS/datum, DEM / polygon versions, point definitions and transformation pipeline. Transform points to EPSG:4326 in QGIS/GDAL (do not simply relabel source GDA94/GDA2020/MGA coordinates as geographic degrees). Inspect both points against the catchment and drainage path; do not substitute centroids for outlets or silently coerce outside/multipart centroids. The tool validates the declared CRS and signed Australian range only, not the datum operation or polygon geometry. The web page says decimal degrees; the exact accepted datum is a live qualification item.
2. Run PR #5 in its own approved checkout. Supply `--handoff` pointing to its original output directory containing:
   - `input_catchments.csv` (exact Ryan columns `Catchment,AreaKm2,OutletX,OutletY,CentroidX,CentroidY`);
   - `rffe_request_manifest.csv` (ID, PR #5 request hash and readiness);
   - `catchments.csv` (original values, CRS and source).
   The tool verifies numeric equality across files, uniqueness and safe ID, and recomputes the PR #5 SHA-256 over sorted compact JSON containing the six fields. The geometry source must be nonblank. The Australian bounding rectangle is a typo guard; it cannot establish geographic eligibility or catchment suitability. No failed request is given a zero flow.
3. Run `prepare` in a new local staging folder. This copies the input bytes, creates `capture_receipts_template.csv` with blank observed evidence, `response_schema_template.csv` with the observed 2016 v1 mapping and blank evidence, and `prepared_requests.json` listing **expected** POST fields and their canonical SHA-256. The latter is not a capture; do not fill a successful receipt by copying expected values without observing the actual request.
4. Only once the owner approves the service terms, permitted batching and an HTTPS-only Ryan transport with request/response receipt preservation, execute the existing Ryan batch client (its documented options are `--input-dir` and `--output-dir`) in a separate, empty local output directory. Review actual submitted values and service echo; record actual POST fields, retrieval UTC, HTTP status, final service/model/region version, redirect/TLS evidence and raw response bytes even for unsuccessful responses. Use a safe neutral ID and no confidential catchment submission without specific permission. Capture request evidence and UI comparison outside this public repo. The pinned HTTP client cannot be used as an accepted live transport merely because an HTTPS final URL appears.
5. Copy the completed receipt and mapping to the local capture directory, naming them `capture_receipts.csv` and `response_schema.csv`. Retain native `rffe_results.csv`, each exact `<Catchment>_rffe.txt` (and failed body if available), `all_catchment_results.csv`, `failed_catchments.csv` and other request/UI evidence from the same run. No stale mixed-run files. Independently retain the complete original transport capture folder, including actual prepared form bytes, decoded HTTP entity bytes/partial prefixes, status, timestamps, hashes and manifests; the interchange only snapshots its recognised artifacts. A transport capture marked complete for review is not an independently attested receipt, a verified service/model or approval. Record a receipt at capture time, not inferred after the fact from a CSV or filesystem timestamp.
6. Run `review` with the original handoff, capture, new output, and approved pinned parser as above. Inspect status, warnings, original response, native table, source/version, schema evidence, geometry, case-specific suitability and UI agreement. `REVIEW_CANDIDATE` only means all software gates passed. For official exclusions or uncertain applicability do not promote any candidate. For low-accuracy or atypical conditions review analogous gauged records and document judgment. An arid-zone return must be explicitly qualified against the currently observed service version.
7. An engineer signs off selected rows **outside this helper** and records their identity, review date, decision, evidence bundle reference and limitations in the PR #5 `source` field, retaining original provenance. Only then copy them to a separate reviewed CSV for `regional_flow --rffe-results reviewed.csv`. Do not rename the synthetic or unreviewed candidate file and mistake it for approved data. PR #5's import accepts structurally valid rows and does not itself validate RFFE suitability or receipt claims. Keep both PRs independent until their respective acceptance is complete.

## Capture contract

Use UTF-8 CSV (optional BOM); exact header sets except `catchments.csv` may include additional PR #5 fields. Text fields are trimmed; numeric fields use point decimal notation, no percent suffix or thousand separators. Native mapping is explicit, version-specific and must be independently checked against UI.

| Receipt columns | Description |
| --- | --- |
| catchment_id, request_id | Case-exact PR #5 identifiers; no filename/path is accepted from a receipt. |
| input_sha256, native_sha256, raw_sha256 | SHA-256 of exact input/native/raw file bytes. An absent native/raw file uses blank; a declared hash that no longer matches is unverified. Ryan's text output is UTF-8 re-encoded HTML, not necessarily original HTTP body bytes. Preserve transport-level bytes separately on approved capture. |
| source_kind, approval_reference | `synthetic`, `authorized_reference`, or `approved_local`; actual local data authorisation/terms reference. Do not commit real receipts. |
| client_commit | Exact inspected Ryan revision (must be requalified if changed). |
| service_url, model_version, retrieved_utc, outcome, http_status, detail | For success, exact reviewed HTTPS endpoint `https://rffe.arr-software.org/`, observed nonblank version, timezone-aware UTC ISO timestamp, `success`, 200 and diagnostic. Failure outcomes: `timeout`, `http_error`, `unexpected_response`, `no_response`; document details and preserve available body. |
| submitted_payload_sha256, submission_evidence | Capture *actual* posted field/string pairs and hash sorted compact JSON encoded UTF-8; reference local capture of exact POST, UI echo and TLS/redirect evidence. Match to prepared expected fields. Not a hash of encoded HTTP wire bytes, not a signature. |
| region_class, nearest_gauge_km, urban_percent | Region `data_rich`, `arid`, `fringe` or unknown; distance to nearest model-development gauge, not arbitrary gauge; percent urbanized (0–100). |
| significantly_modified, atypical, applicability_evidence | `yes`, `no`, `unknown`; assess runoff alteration due to dams/weirs, widespread clearing, farming, drainage/irrigation, mining and similar impacts; document underlying site and analog-gauge evidence, local storage and drainage characteristics. |
| service_warnings | Record actual visible warnings/limitations or explicitly `none observed`. Text is retained and warnings are carried into candidate sources. |

Hash an existing file locally, e.g. PowerShell `(Get-FileHash -Algorithm SHA256 path/to/file).Hash.ToLowerInvariant()`. Capture canonical POST hash with the same sorted compact JSON rule as `payload_digest`; use the *observed* strings. The receipts are attestations by the authorised operator; file hashes and replay prove consistency, not that the server actually returned a file or that its input echo is true.

`response_schema.csv` has a single row: `native_headers` (all actual native CSV headers separated by `|`), explicit ID, event, flow and bound column names, `aep_unit` (the event-label encoding), `flow_unit=m3/s`, `confidence_level_percent=90`, `model_version` (must match receipt), and `schema_evidence` (observed model/response version, UI labels and capture reference). The single supported non-synthetic mapping is:

| Field | Value |
| --- | --- |
| native_headers | `aep\|upper_limit\|lower_limit\|flow\|Catchment` (order may vary; exact set required) |
| id_column / aep_column | `Catchment` / `aep` |
| flow_column / lower_column / upper_column | `flow` / `lower_limit` / `upper_limit` |
| aep_unit / model_version | `rffe_2016_v1_reciprocal_label` / `RFFE Model 2016 v1` |

The embedded script's misleadingly named `aep` labels **2, 5, 10, 20, 50, 100** map to UI percentages **50, 20, 10, 5, 2, 1**, respectively. This is an exact six-value lookup, not a general ARI-to-AEP conversion. The official downloadable JSON has the equivalent table in `weighted_resp_rounded`, not its top-level `results` (nearby gauges); unrounded/base tables are separate. The package reuses Ryan's HTML parser, not a new JSON parser. Do not use a stale banner in the JSON text summary as the observed model version; compare the UI and version fields. The synthetic fixture's `percent` encoding is restricted to synthetic model markers and does not accept the native `aep` column. Unknown models, renamed/extra/duplicate columns, unsupported labels, incomplete bounds or evidence shifts block a candidate. No implicit aliases, general fraction/ARI conversions, bound estimation, interpolation or additional unit conversions. Inspect the actual raw response schema and capture evidence before filling this file; the template alone is never evidence.

## Outputs and dispositions

| Output | Interpretation |
| --- | --- |
| `catchment_status.csv` | One status per PR #5 catchment, reason, flags, number of native events parsed before final evidence/applicability checks and retained raw hash. |
| `rffe_review_candidate.csv` | Exactly PR #5 fields: `catchment_id,request_id,aep_percent,flow_m3s,lower_m3s,upper_m3s,source`. Only fully valid six-event candidates. Explicit unapproved marker and source metadata including event-label encoding. No placeholders or zeros. |
| `handoff/`, `capture/` | Byte copies of the three handoff inputs and available recognised capture artifacts; no unrelated local files copied. Preserve remaining independent UI/POST/transport receipts in the approved local capture archive. Raw data is not sanitized: treat HTML as data and import CSV safely, not as executable content. |
| `review_manifest.json` | Workflow version, UTC, pin and replay status, counts and hash for each output file. Written last; absence means incomplete publication. New-only outputs; not a multi-file atomic transaction. |

All six event probabilities must be present once, with positive finite discharges and two positive ordered bounds bracketing the estimate. Discharge must be nondecreasing as AEP decreases. Non-synthetic success requires matching raw replay. Unavailable inputs, missing receipts, unverified evidence, failed retrievals, missing raw/native data, schema errors, invalid/incomplete responses, unsuitable catchments and unverified applicability emit no candidate. CLI exit 0 = all structurally valid candidates (not approval); 2 = completed review with one or more blocked catchments; 1 = input/configuration/publication failure. Errors before publication do not create a result directory.

No automatic retries, remote requests, GIS operation, Excel workbook conversion, model computation, adjustments for nonstationarity or engineering selection. See the [acceptance matrix](../work/issue-6-rffe-qualification.md#remaining-live-and-native-acceptance).


## December 9 continuation: offline transport archive audit

The original Ryan parser pin remains unchanged. Successful non-synthetic receipts now fail closed even when raw replay and applicability checks pass: the pinned HTTP retrieval client has not been qualified for secure live capture. Synthetic controls and existing failure dispositions remain available.

Inspect a **pristine**, separate private capture archive generated by the proposed v1 HTTPS client (before adding operator receipts/schema files):

```powershell
python -m improvement_opportunities.rffe_review audit-transport --handoff C:/review/original-handoff --capture C:/review/pristine-capture
```

This read-only command compares the checked handoff and actual encoded form fields, input and output hashes, start/final inventory, declared HTTPS controls, entity-to-replay encoding and attempted sequence. Exit 0 means all declared structural captures passed consistency checks; 2 means a consistent archive includes failed/unattempted cases; 1 means malformed/missing/inconsistent evidence or configuration. It does not authenticate service transactions, validate numerical CSV contents, check source identity, enforce timestamps/cadence, approve geometry or create receipts. Use only bounded trusted local archives (files are read into memory); retain originals. Do not run the proposed downloader against the live service. The existing separate review command remains necessary for numerical/schema/applicability checks. A new owner-approved transport pin and acceptance change are required to enable real candidates.

Downstream: PR #5 consumes the seven-field reviewed CSV; PR #20 consumes the completed PR #5 run, not the archive or candidate CSV. Both retain external-review status rather than approval. Never import an unapproved candidate into a real project. The current #5 importer accepts structurally valid candidates, so the integration owner must enforce signed engineering approval before import; no shared contract has been changed here.


Archive JSON must have unique object keys, including nested records; contradictory duplicate declarations are rejected. Byte counts and terminal counts must be JSON integers (not booleans or floating-point values), and HTTP status must be an integer or null. These are consistency checks, not service authentication.
