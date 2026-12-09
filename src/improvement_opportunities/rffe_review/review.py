"""Validate Ryan Tools interchange, preserve evidence and create unapproved comparison candidates."""

import csv
import hashlib
import io
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from itertools import pairwise
from math import isfinite
from pathlib import Path
from types import ModuleType
from typing import Protocol, cast

VERSION = "0.2.0-review"
RYAN_COMMIT = "575409ad2a3f0be69ebdd052b54b8fd4aeec2480"
RYAN_STANDALONE_BLOB = "2e88fbf91449cce41e0da98823e42a968d71e341"
SERVICE = "https://rffe.arr-software.org/"
AEPS = (50, 20, 10, 5, 2, 1)
RFFE_2016_VERSION = "RFFE Model 2016 v1"
RFFE_2016_ENCODING = "rffe_2016_v1_reciprocal_label"
# Exact pairs observed in the service UI and its embedded results array, not a general ARI conversion.
RFFE_2016_AEP = {2: 50, 5: 20, 10: 10, 20: 5, 50: 2, 100: 1}
RFFE_2016_COLUMNS = {
    "id_column": "Catchment",
    "aep_column": "aep",
    "flow_column": "flow",
    "lower_column": "lower_limit",
    "upper_column": "upper_limit",
}
REQUEST_FIELDS = ("Catchment", "AreaKm2", "OutletX", "OutletY", "CentroidX", "CentroidY")
MANIFEST_FIELDS = ("catchment_id", "request_id", "status", "reason")
GEOMETRY_FIELDS = (
    "catchment_id",
    "area_km2",
    "outlet_lon_deg",
    "outlet_lat_deg",
    "centroid_lon_deg",
    "centroid_lat_deg",
    "coordinate_crs",
    "geometry_source",
)
REVIEW_FIELDS = ("catchment_id", "request_id", "aep_percent", "flow_m3s", "lower_m3s", "upper_m3s", "source")
SCHEMA_FIELDS = (
    "native_headers",
    "id_column",
    "aep_column",
    "flow_column",
    "lower_column",
    "upper_column",
    "aep_unit",
    "flow_unit",
    "confidence_level_percent",
    "model_version",
    "schema_evidence",
)
RECEIPT_FIELDS = (
    "catchment_id",
    "request_id",
    "input_sha256",
    "native_sha256",
    "source_kind",
    "client_commit",
    "service_url",
    "model_version",
    "retrieved_utc",
    "outcome",
    "http_status",
    "detail",
    "raw_sha256",
    "submitted_payload_sha256",
    "submission_evidence",
    "approval_reference",
    "region_class",
    "nearest_gauge_km",
    "urban_percent",
    "significantly_modified",
    "atypical",
    "applicability_evidence",
    "service_warnings",
)
STATUS_FIELDS = ("catchment_id", "request_id", "status", "reason", "warnings", "events", "raw_sha256")
OUTCOMES = ("success", "timeout", "http_error", "unexpected_response", "no_response")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def csv_rows(data: bytes, fields: tuple[str, ...], *, subset: bool = False) -> list[dict[str, str]]:
    """Read one byte snapshot, rejecting duplicate headers and ragged rows."""
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    headers = reader.fieldnames or []
    if len(headers) != len(set(headers)) or not set(fields) <= set(headers):
        raise ValueError(f"Missing or duplicate headers; expected {fields}")
    if not subset and set(headers) != set(fields):
        raise ValueError(f"Unexpected headers; expected {fields}")
    rows: list[dict[str, str]] = []
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError(f"Wrong column count at line {reader.line_num}")
        rows.append({k: v.strip() for k, v in row.items()})
    return rows


def safe_id(value: str) -> str:
    if (
        not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", value)
        or value.endswith(".")
        or re.fullmatch(r"(?i:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])", value.split(".")[0])
    ):
        raise ValueError("Unsafe catchment ID")
    return value


def keyed(rows: list[dict[str, str]], field: str) -> dict[str, dict[str, str]]:
    result: dict[str, dict[str, str]] = {}
    seen: set[str] = set()
    for row in rows:
        key = safe_id(row[field])
        if key.casefold() in seen:
            raise ValueError(f"Duplicate catchment ID: {key}")
        result[key] = row
        seen.add(key.casefold())
    return result


def number(value: str) -> float:
    result = float(value)
    if not isfinite(result):
        raise ValueError("Non-finite value")
    return result


@dataclass(frozen=True)
class Request:
    """PR #5 request identity and effective numeric inputs, not a service transaction ID."""

    identifier: str
    request_id: str
    values: dict[str, float | str]


def request_from_row(row: dict[str, str]) -> Request:
    """Validate Australia coordinate guard and recompute the pinned PR #5 handoff hash."""
    identifier = safe_id(row["Catchment"])
    values: dict[str, float | str] = {"Catchment": identifier}
    numbers = {field: number(row[field]) for field in REQUEST_FIELDS[1:]}
    if numbers["AreaKm2"] <= 0:
        raise ValueError("Area must be positive km²")
    for x, y in (("OutletX", "OutletY"), ("CentroidX", "CentroidY")):
        if not 112 <= numbers[x] <= 155 or not -45 <= numbers[y] <= -9:
            raise ValueError("Outside Australian coordinate guard: use signed longitude/latitude degrees")
    values.update(numbers)
    # Pinned PR #5 interchange contract, not a hash of an HTTP body or an authenticity signature.
    key = digest(json.dumps(values, sort_keys=True, separators=(",", ":")).encode())
    return Request(identifier, key, values)


def expected_payload(req: Request) -> dict[str, str]:
    """Expected form fields from the inspected Ryan v6 payload contract; no request is sent."""
    names = ("catchment_name", "area", "lono", "lato", "lonc", "latc")
    return {name: str(req.values[field]) for name, field in zip(names, REQUEST_FIELDS, strict=True)}


def payload_digest(payload: dict[str, str]) -> str:
    """Canonical field/value hash, distinct from PR #5 hash and HTTP wire bytes."""
    return digest(json.dumps(payload, sort_keys=True, separators=(",", ":")).encode())


def load_handoff(snapshots: dict[str, bytes]) -> tuple[dict[str, Request], dict[str, dict[str, str]]]:
    """Cross-check effective input, PR #5 manifest and original geometry provenance."""
    manifest = keyed(csv_rows(snapshots["rffe_request_manifest.csv"], MANIFEST_FIELDS), "catchment_id")
    geometry = keyed(csv_rows(snapshots["catchments.csv"], GEOMETRY_FIELDS, subset=True), "catchment_id")
    request_rows = keyed(csv_rows(snapshots["input_catchments.csv"], REQUEST_FIELDS), "Catchment")
    if not manifest or set(manifest) != set(geometry):
        raise ValueError("Missing or mismatched manifest/geometry IDs")
    if any(r["status"] not in ("READY_FOR_REVIEW", "UNAVAILABLE") for r in manifest.values()):
        raise ValueError("Unsupported PR #5 request status")
    ready = {key for key, row in manifest.items() if row["status"] == "READY_FOR_REVIEW"}
    if ready != set(request_rows):
        raise ValueError("Request input IDs do not match READY_FOR_REVIEW manifest")
    requests: dict[str, Request] = {}
    for key, row in request_rows.items():
        req = request_from_row(row)
        if manifest[key]["request_id"] != req.request_id:
            raise ValueError(f"{key}: stale request hash")
        geo = geometry[key]
        if geo["coordinate_crs"] != "EPSG:4326" or not geo["geometry_source"]:
            raise ValueError(f"{key}: EPSG:4326 and reviewed geometry provenance required")
        for native, source in zip(REQUEST_FIELDS[1:], GEOMETRY_FIELDS[1:6], strict=True):
            if req.values[native] != number(geo[source]):
                raise ValueError(f"{key}: geometry and effective input disagree on {native}")
        requests[key] = req
    return requests, manifest


@dataclass(frozen=True)
class Event:
    aep: int
    flow: float
    lower: float
    upper: float


def parse_events(rows: list[dict[str, str]], schema: dict[str, str]) -> list[Event]:
    """Use explicit, reviewed native column mapping; never guess units, interpolate or fill."""
    events: dict[int, Event] = {}
    for row in rows:
        label = number(row[schema["aep_column"]])
        if schema["aep_unit"] == RFFE_2016_ENCODING and schema["model_version"] == RFFE_2016_VERSION:
            if label not in RFFE_2016_AEP:
                raise ValueError(f"Unsupported RFFE 2016 v1 native event label: {label}")
            key = RFFE_2016_AEP[int(label)]
        elif schema["aep_unit"] == "percent" and "synthetic" in schema["model_version"].casefold():
            if label not in AEPS:
                raise ValueError(f"Unsupported AEP percent: {label}")
            key = int(label)
        else:
            raise ValueError("Unqualified model or event label encoding")
        if key in events:
            raise ValueError(f"Duplicate AEP: {key}")
        flow, lo, hi = (number(row[schema[field]]) for field in ("flow_column", "lower_column", "upper_column"))
        if not 0 < lo <= flow <= hi:
            raise ValueError(f"Invalid or unbracketed 90% interval at AEP {key}")
        events[key] = Event(key, flow, lo, hi)
    ordered = [events[aep] for aep in AEPS if aep in events]
    if any(b.flow < a.flow for a, b in pairwise(ordered)):
        raise ValueError("Peak flows decrease as AEP decreases")
    return ordered


def read_schema(data: bytes) -> tuple[dict[str, str], tuple[str, ...]]:
    rows = csv_rows(data, SCHEMA_FIELDS)
    if len(rows) != 1:
        raise ValueError("Exactly one response schema row required")
    schema = rows[0]
    headers = tuple(schema["native_headers"].split("|"))
    mapped = tuple(schema[key] for key in SCHEMA_FIELDS[1:6])
    if (
        not all(headers)
        or len(set(headers)) != len(headers)
        or schema["id_column"] != "Catchment"
        or len(set(mapped)) != 5
        or not set(mapped) <= set(headers)
        or schema["flow_unit"] != "m3/s"
        or schema["confidence_level_percent"] != "90"
        or not schema["model_version"]
        or not schema["schema_evidence"]
    ):
        raise ValueError("Unverified mapping: distinct columns, m3/s and 90% interval required")
    if schema["model_version"] == RFFE_2016_VERSION:
        if (
            schema["aep_unit"] != RFFE_2016_ENCODING
            or any(schema[key] != value for key, value in RFFE_2016_COLUMNS.items())
            or set(headers) != set(RFFE_2016_COLUMNS.values())
        ):
            raise ValueError("RFFE 2016 v1 requires the observed native event labels and exact columns")
    elif not (
        "synthetic" in schema["model_version"].casefold()
        and schema["aep_unit"] == "percent"
        and schema["aep_column"] != "aep"
    ):
        raise ValueError("Unqualified response model or event label encoding")
    return schema, headers


def applicability(req: Request, receipt: dict[str, str]) -> tuple[str, list[str]]:
    """Screen official limits from explicit locally reviewed observations; never infer region from coordinates."""
    warnings: list[str] = []
    area = float(req.values["AreaKm2"])
    if area < 0.5 or area > 1000:
        warnings.append("LOW_ACCURACY_AREA")
    region = receipt["region_class"]
    if region == "arid":
        warnings.append("LOW_ACCURACY_ARID; 2016 v1 changelog reports temporary result suspension")
    if region == "fringe":
        warnings.append("FRINGE_INTERPOLATION_REVIEW")
    if receipt["atypical"] == "yes":
        warnings.append("ATYPICAL_CATCHMENT_REVIEW")
    urban = number(receipt["urban_percent"]) if receipt["urban_percent"] else None
    if urban is not None and not 0 <= urban <= 100:
        raise ValueError("Invalid urban percentage")
    if (urban is not None and urban > 10) or receipt["significantly_modified"] == "yes":
        return "UNSUITABLE", warnings
    if not receipt["nearest_gauge_km"] or urban is None:
        return "APPLICABILITY_UNVERIFIED", warnings
    distance = number(receipt["nearest_gauge_km"])
    if distance < 0:
        raise ValueError("Invalid nearest-gauge distance or urban percentage")
    if distance > 300:
        warnings.append("LOW_ACCURACY_GAUGE_DISTANCE")
    if (
        region not in ("data_rich", "arid", "fringe")
        or receipt["significantly_modified"] != "no"
        or receipt["atypical"] not in ("yes", "no")
        or not receipt["applicability_evidence"]
    ):
        return "APPLICABILITY_UNVERIFIED", warnings
    return "REVIEW_CANDIDATE", warnings


def verify_receipt(req: Request, receipt: dict[str, str], input_sha: str, native_sha: str) -> None:
    """Validate recorded capture metadata. These are attestations, not independent proof of retrieval."""
    if receipt["request_id"] != req.request_id or receipt["input_sha256"] != input_sha:
        raise ValueError("Stale request or input snapshot")
    if receipt["native_sha256"] != native_sha:
        raise ValueError("Native CSV snapshot mismatch")
    if receipt["source_kind"] not in ("synthetic", "authorized_reference", "approved_local"):
        raise ValueError("Unknown data approval category")
    if not receipt["approval_reference"]:
        raise ValueError("Missing approval reference")
    if receipt["client_commit"] != RYAN_COMMIT:
        raise ValueError("Unqualified Ryan Tools revision")
    stamp = datetime.fromisoformat(receipt["retrieved_utc"].replace("Z", "+00:00"))
    offset = stamp.utcoffset()
    if offset is None or offset.total_seconds() != 0:
        raise ValueError("Retrieval timestamp must be timezone-aware UTC")
    if receipt["outcome"] not in OUTCOMES:
        raise ValueError("Unknown retrieval outcome")
    if receipt["outcome"] == "success":
        if receipt["service_url"] != SERVICE or receipt["http_status"] != "200":
            raise ValueError("Success requires verified HTTPS service endpoint and HTTP 200")
        if not receipt["service_warnings"]:
            raise ValueError("Record service warnings, or explicitly state none observed")
        if receipt["submitted_payload_sha256"] != payload_digest(expected_payload(req)):
            raise ValueError("Submitted payload hash differs from prepared Ryan form fields")
        if not receipt["submission_evidence"]:
            raise ValueError("Missing capture evidence for submitted inputs and HTTPS transport")
        if not receipt["model_version"]:
            raise ValueError("Missing observed model version")
        if receipt["source_kind"] != "synthetic" and receipt["model_version"] != RFFE_2016_VERSION:
            raise ValueError("Unqualified response model for a non-synthetic capture")


def safe_cell(value: object) -> object:
    """Keep analyst-opened CSV text from executing as formulas."""
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, object]]) -> None:
    with path.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields))
        writer.writeheader()
        writer.writerows({k: safe_cell(v) for k, v in row.items()} for row in rows)


class RyanCatchment(Protocol):
    def parse(self, html: str) -> tuple[object, object]: ...


class NativeTable(Protocol):
    def to_dict(self, *, orient: str) -> object: ...


def load_ryan_replay(script: Path) -> Callable[[Request, bytes, dict[str, str]], list[Event]]:
    """Load only the exact inspected standalone source; invoke parse, never fetch/process/main."""
    code = script.read_bytes().replace(b"\r\n", b"\n")
    blob = hashlib.sha1(f"blob {len(code)}\0".encode() + code).hexdigest()
    if blob != RYAN_STANDALONE_BLOB:
        raise ValueError("Ryan standalone source blob differs from the inspected revision")
    module = ModuleType("_issue6_pinned_ryan_rffe")
    module.__file__ = str(script.absolute())
    # dataclass inspects its own defining module. No source text is distributed here.
    if module.__name__ in sys.modules:
        raise RuntimeError("Ryan replay module name already in use")
    sys.modules[module.__name__] = module
    try:
        exec(compile(code, module.__file__, "exec"), module.__dict__)
    finally:
        del sys.modules[module.__name__]
    factory = cast(Callable[..., RyanCatchment], module.Catchment)

    def replay(req: Request, raw: bytes, schema: dict[str, str]) -> list[Event]:
        html = raw.decode("utf-8")
        if "<script>" not in html or "results =" not in html:
            raise ValueError("Raw HTML does not satisfy Ryan response markers")
        v = req.values
        ct = factory(req.identifier, *(float(v[field]) for field in REQUEST_FIELDS[1:]))
        table, _ = ct.parse(html)
        records = cast(NativeTable, table).to_dict(orient="records")
        if not isinstance(records, list):
            raise ValueError("Ryan parser did not return records")
        rows: list[dict[str, str]] = []
        for record in cast(list[object], records):
            if not isinstance(record, dict):
                raise ValueError("Ryan parser returned non-record data")
            typed = cast(dict[object, object], record)
            # Ryan's process method adds Catchment after parse; that ID is not part of the raw array.
            expected_columns = set(schema["native_headers"].split("|")) - {schema["id_column"]}
            if set(typed) != expected_columns:
                raise ValueError("Raw parsed table columns disagree with the reviewed schema")
            rows.append({str(k): str(value) for k, value in typed.items()})
        return parse_events(rows, schema)

    return replay


def run_review(handoff: Path, capture: Path, output: Path, *, ryan_script: Path | None = None) -> dict[str, int]:
    """Review offline, publish to a fresh directory, retain inputs and raw bytes even for failed captures."""
    handoff_files = {
        name: (handoff / name).read_bytes()
        for name in (
            "input_catchments.csv",
            "rffe_request_manifest.csv",
            "catchments.csv",
        )
    }
    requests, manifest = load_handoff(handoff_files)
    replay = load_ryan_replay(ryan_script) if ryan_script is not None else None
    input_sha = digest(handoff_files["input_catchments.csv"])
    evidence: dict[str, bytes] = {f"handoff/{name}": data for name, data in handoff_files.items()}
    for name in (
        "capture_receipts.csv",
        "response_schema.csv",
        "rffe_results.csv",
        "failed_catchments.csv",
        "all_catchment_results.csv",
    ):
        path = capture / name
        if path.is_file():
            evidence[f"capture/{name}"] = path.read_bytes()
    receipts = (
        keyed(csv_rows(evidence["capture/capture_receipts.csv"], RECEIPT_FIELDS), "catchment_id")
        if "capture/capture_receipts.csv" in evidence
        else {}
    )
    if not set(receipts) <= set(requests):
        raise ValueError("Receipt refers to unknown or unavailable catchment")
    native = evidence.get("capture/rffe_results.csv")
    native_sha = digest(native) if native is not None else ""
    schema_data = evidence.get("capture/response_schema.csv")
    schema: dict[str, str] = {}
    grouped: dict[str, list[dict[str, str]]] = {key: [] for key in requests}
    schema_error = ""
    try:
        if schema_data is None:
            raise ValueError("Response schema mapping absent")
        schema, headers = read_schema(schema_data)
        if native is not None:
            for row in csv_rows(native, headers):
                key = row[schema["id_column"]]
                if key not in requests:
                    raise ValueError("Native results contain unknown catchment ID")
                grouped[key].append(row)
    except (ValueError, csv.Error) as exc:
        schema_error = str(exc)

    statuses: list[dict[str, object]] = []
    candidates: list[dict[str, object]] = []
    counts: dict[str, int] = {}
    for key, manifest_row in manifest.items():
        request = requests.get(key)
        receipt = receipts.get(key)
        warnings: list[str] = []
        events: list[Event] = []
        raw_sha = ""
        reason = ""
        if request is None:
            status, reason = "INPUT_UNAVAILABLE", manifest_row["reason"]
        else:
            # Derive the only admissible filename from the already validated ID; never follow a receipt path.
            raw_path = capture / f"{key}_rffe.txt"
            raw = raw_path.read_bytes() if raw_path.is_file() else None
            if raw is not None:
                evidence[f"capture/{raw_path.name}"] = raw
                raw_sha = digest(raw)
            if receipt is None:
                status, reason = "MISSING_RECEIPT", "No capture metadata; cannot associate native data with request"
            else:
                if receipt["service_warnings"] and receipt["service_warnings"] != "none observed":
                    warnings.append("SERVICE: " + receipt["service_warnings"])
                try:
                    verify_receipt(request, receipt, input_sha, native_sha)
                    if receipt["raw_sha256"] != raw_sha:
                        raise ValueError("Raw-response snapshot mismatch")
                except ValueError as exc:
                    status, reason = "UNVERIFIED_EVIDENCE", str(exc)
                else:
                    if receipt["outcome"] != "success":
                        status = "RETRIEVAL_FAILED"
                        reason = f"{receipt['outcome']}: {receipt['detail'] or 'No diagnostic recorded'}"
                        if grouped[key]:
                            warnings.append("UNEXPECTED_NATIVE_ROWS_ON_FAILURE")
                    elif not raw:
                        status, reason = "MISSING_RAW_RESPONSE", "Successful retrieval requires nonempty raw HTML"
                    elif b"<script>" not in raw or b"results =" not in raw:
                        status, reason = "INVALID_RESPONSE", "Raw response lacks pinned Ryan response markers"
                    elif native is None:
                        status, reason = "MISSING_NATIVE_RESULTS", "Ryan Tools results CSV absent"
                    elif schema_error:
                        status, reason = "SCHEMA_ERROR", schema_error
                    elif schema["model_version"] != receipt["model_version"]:
                        status, reason = "SCHEMA_ERROR", "Receipt and mapped response model versions differ"
                    else:
                        try:
                            events = parse_events(grouped[key], schema)
                            if replay is not None:
                                if replay(request, raw, schema) != events:
                                    raise ValueError("Native CSV disagrees with pinned Ryan raw-response replay")
                            elif receipt["source_kind"] == "synthetic":
                                warnings.append("RAW_REPLAY_NOT_RUN")
                        except (ValueError, KeyError, TypeError) as exc:
                            status, reason = "INVALID_RESPONSE", str(exc)
                        else:
                            if len(events) != len(AEPS):
                                status = "INCOMPLETE_RESPONSE"
                                missing = [str(aep) for aep in AEPS if aep not in {event.aep for event in events}]
                                reason = "Missing AEP percent: " + ", ".join(missing)
                            elif replay is None and receipt["source_kind"] != "synthetic":
                                status, reason = (
                                    "UNVERIFIED_EVIDENCE",
                                    "Non-synthetic responses require pinned raw replay",
                                )
                            else:
                                try:
                                    status, applicability_warnings = applicability(request, receipt)
                                    warnings.extend(applicability_warnings)
                                except ValueError as exc:
                                    status, reason = "APPLICABILITY_UNVERIFIED", str(exc)
                                else:
                                    reason = {
                                        "REVIEW_CANDIDATE": "Complete structurally valid response; engineer review required",
                                        "UNSUITABLE": "Official RFFE exclusion: urban development or altered runoff",
                                        "APPLICABILITY_UNVERIFIED": "Missing or unknown applicability evidence",
                                    }[status]
                                if status == "REVIEW_CANDIDATE" and receipt["source_kind"] != "synthetic":
                                    status = "UNVERIFIED_EVIDENCE"
                                    reason = "Pinned Ryan HTTP client is not qualified for secure live retrieval"
                                if status == "REVIEW_CANDIDATE":
                                    source = (
                                        f"{receipt['source_kind'].upper()} UNAPPROVED CANDIDATE; {receipt['service_url']}; "
                                        f"model={receipt['model_version']}; event_encoding={schema['aep_unit']}; "
                                        f"retrieved={receipt['retrieved_utc']}; "
                                        f"Ryan={receipt['client_commit']}; raw=capture/{raw_path.name}; "
                                        f"sha256={raw_sha}; receipt=capture/capture_receipts.csv; "
                                        f"warnings={' | '.join(warnings) or 'none recorded'}"
                                    )
                                    for event in events:
                                        candidates.append(
                                            {
                                                "catchment_id": key,
                                                "request_id": request.request_id,
                                                "aep_percent": event.aep,
                                                "flow_m3s": event.flow,
                                                "lower_m3s": event.lower,
                                                "upper_m3s": event.upper,
                                                "source": source,
                                            }
                                        )
        statuses.append(
            {
                "catchment_id": key,
                "request_id": manifest_row["request_id"],
                "status": status,
                "reason": reason,
                "warnings": " | ".join(warnings),
                "events": len(events),
                "raw_sha256": raw_sha,
            }
        )
        counts[status] = counts.get(status, 0) + 1

    # All data is read and validated before publication; a lost/partial directory has no completion marker.
    output.mkdir(parents=True, exist_ok=False)
    for name, data in evidence.items():
        destination = output / name
        destination.parent.mkdir(exist_ok=True)
        with destination.open("xb") as stream:
            stream.write(data)
    write_csv(output / "catchment_status.csv", STATUS_FIELDS, statuses)
    write_csv(output / "rffe_review_candidate.csv", REVIEW_FIELDS, candidates)
    completion = {
        "version": VERSION,
        "utc": datetime.now(UTC).isoformat(),
        "engineering_status": "unapproved offline candidates; not authenticated service results",
        "ryan_source_commit": RYAN_COMMIT,
        "ryan_replay_blob": RYAN_STANDALONE_BLOB if replay is not None else None,
        "counts": counts,
        "candidate_rows": len(candidates),
        "outputs": {
            p.relative_to(output).as_posix(): digest(p.read_bytes()) for p in sorted(output.rglob("*")) if p.is_file()
        },
    }
    with (output / "review_manifest.json").open("x", encoding="utf-8") as stream:
        json.dump(completion, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return counts


def check_handoff(handoff: Path) -> int:
    """Read-only preflight. Returns count of valid requests, never submits any data."""
    requests, _ = load_handoff(
        {
            name: (handoff / name).read_bytes()
            for name in (
                "input_catchments.csv",
                "rffe_request_manifest.csv",
                "catchments.csv",
            )
        }
    )
    return len(requests)


def prepare_capture(handoff: Path, output: Path) -> int:
    """Write only a new local staging folder with expected fields and blank evidence templates."""
    snapshots = {
        name: (handoff / name).read_bytes()
        for name in (
            "input_catchments.csv",
            "rffe_request_manifest.csv",
            "catchments.csv",
        )
    }
    requests, _ = load_handoff(snapshots)
    if not requests:
        raise ValueError("No eligible requests to prepare")
    output.mkdir(parents=True, exist_ok=False)
    with (output / "input_catchments.csv").open("xb") as stream:
        stream.write(snapshots["input_catchments.csv"])
    input_sha = digest(snapshots["input_catchments.csv"])
    write_csv(
        output / "capture_receipts_template.csv",
        RECEIPT_FIELDS,
        [
            {
                "catchment_id": req.identifier,
                "request_id": req.request_id,
                "input_sha256": input_sha,
                "client_commit": RYAN_COMMIT,
            }
            for req in requests.values()
        ],
    )
    write_csv(
        output / "response_schema_template.csv",
        SCHEMA_FIELDS,
        [
            {
                "native_headers": "|".join(RFFE_2016_COLUMNS.values()),
                **RFFE_2016_COLUMNS,
                "aep_unit": RFFE_2016_ENCODING,
                "flow_unit": "m3/s",
                "confidence_level_percent": "90",
                "model_version": RFFE_2016_VERSION,
            }
        ],
    )
    with (output / "prepared_requests.json").open("x", encoding="utf-8") as stream:
        json.dump(
            {
                "notice": "Expected fields only; no request made; never treat this as captured evidence",
                "input_sha256": input_sha,
                "requests": [
                    {
                        "request_id": req.request_id,
                        "expected_payload": expected_payload(req),
                        "expected_payload_sha256": payload_digest(expected_payload(req)),
                    }
                    for req in requests.values()
                ],
            },
            stream,
            indent=2,
            allow_nan=False,
        )
        stream.write("\n")
    return len(requests)
