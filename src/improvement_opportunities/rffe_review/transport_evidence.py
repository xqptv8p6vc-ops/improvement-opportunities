"""Read-only consistency audit of the proposed v1 transport archive, never an approval."""

import hashlib
import json
from pathlib import Path
from typing import cast
from urllib.parse import parse_qsl

SERVICE = "https://rffe.arr-software.org/"
FAILURES = {"timeout", "http_error", "unexpected_response", "no_response"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def object_record(data: bytes) -> dict[str, object]:
    def unique(pairs: list[tuple[str, object]]) -> dict[str, object]:
        record: dict[str, object] = {}
        for key, item in pairs:
            if key in record:
                raise ValueError(f"Duplicate JSON key: {key}")
            record[key] = item
        return record

    value: object = json.loads(data, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("Expected JSON object")
    return cast(dict[str, object], value)


def audit_transport(capture: Path, input_bytes: bytes, payloads: dict[str, dict[str, str]]) -> dict[str, str]:
    """Check a pristine capture archive against prepared inputs, not against its own declarations alone.

    Payloads must come from the existing checked handoff. Results are transport dispositions,
    not service-authenticated receipts. Never use this as an engineering approval or import file.
    """
    names = list(payloads)
    if not names or any(not name or Path(name).name != name or any(c in name for c in "/\\:") for name in names):
        raise ValueError("Expected validated catchment IDs")
    entries = list(capture.iterdir())
    if any(p.is_symlink() or not p.is_file() for p in entries):
        raise ValueError("Capture archive must contain ordinary files only")
    files = {p.name: p.read_bytes() for p in entries}
    manifest_data = files.pop("capture_manifest.json", None)
    if manifest_data is None:
        raise ValueError("Missing final capture manifest")
    manifest = object_record(manifest_data)
    if manifest.get("files_sha256") != {name: sha(data) for name, data in files.items()}:
        raise ValueError("Capture inventory or file hashes differ from final manifest")
    started = object_record(files.get("capture_started.json", b"null"))
    if any(manifest.get(key) != value for key, value in started.items()):
        raise ValueError("Start and final capture metadata disagree")
    if (
        started.get("schema") != "rffe_transport_review_v1"
        or started.get("service_url") != SERVICE
        or started.get("planned_catchments") != names
        or started.get("input_sha256") != sha(input_bytes)
        or files.get("input_catchments.csv") != input_bytes
    ):
        raise ValueError("Capture does not match the checked handoff")
    allowed = {
        "capture_started.json",
        "input_catchments.csv",
        "rffe_results.csv",
        "all_catchment_results.csv",
        "failed_catchments.csv",
    }
    outcomes: dict[str, str] = {}
    stopped = False
    for name in names:
        metadata_name = f"{name}_transport.json"
        form_name = f"{name}_request.form"
        body_name = f"{name}_response.bin"
        raw_name = f"{name}_rffe.txt"
        if stopped:
            outcomes[name] = "not_attempted"
            continue
        if metadata_name not in files or form_name not in files:
            raise ValueError("Missing attempted request evidence")
        allowed.update((metadata_name, form_name))
        meta = object_record(files[metadata_name])
        form = files[form_name]
        fields = parse_qsl(form.decode("ascii"), keep_blank_values=True, strict_parsing=True, errors="strict")
        expected = payloads[name]
        canonical = json.dumps(expected, sort_keys=True, separators=(",", ":")).encode()
        if (
            len(fields) != len(expected)
            or dict(fields) != expected
            or meta.get("prepared_payload") != expected
            or meta.get("prepared_payload_sha256") != sha(canonical)
            or meta.get("catchment_id") != name
            or meta.get("request_body_file") != form_name
            or meta.get("request_body_sha256") != sha(form)
            or meta.get("method") != "POST"
            or meta.get("requested_url") != SERVICE
            or meta.get("tls_certificate_verification_required") is not True
            or meta.get("automatic_redirects") is not False
            or type(meta.get("automatic_retries")) is not int
            or meta.get("automatic_retries") != 0
        ):
            raise ValueError("Prepared request or declared transport differs from expected contract")
        for artifact, file_key, hash_key in (
            (body_name, "body_file", "body_sha256"),
            (raw_name, "raw_file", "raw_sha256"),
        ):
            data = files.get(artifact)
            if data is not None:
                allowed.add(artifact)
            if meta.get(file_key) != (artifact if data is not None else None) or meta.get(hash_key) != (
                sha(data) if data is not None else None
            ):
                raise ValueError("Response evidence identity or hash mismatch")
        body = files.get(body_name)
        raw = files.get(raw_name)
        complete = meta.get("body_complete")
        if (
            type(complete) is not bool
            or type(meta.get("body_size_bytes")) is not int
            or meta.get("body_size_bytes") != len(body or b"")
        ):
            raise ValueError("Invalid response length or completeness declaration")
        if raw is not None:
            encoding = meta.get("text_encoding")
            if complete is not True or body is None or not isinstance(encoding, str):
                raise ValueError("Replay text requires a complete entity and known encoding")
            try:
                replay = body.decode(encoding, errors="strict").encode("utf-8")
            except (LookupError, UnicodeError) as exc:
                raise ValueError("Invalid declared replay encoding") from exc
            if replay != raw:
                raise ValueError("Replay text differs from captured entity")
        http_status = meta.get("http_status")
        if http_status is not None and type(http_status) is not int:
            raise ValueError("HTTP status must be an integer or null")
        outcome = meta.get("outcome")
        if not isinstance(outcome, str):
            raise ValueError("Unknown terminal capture outcome")
        if outcome == "captured_for_review":
            if complete is not True or not raw or meta.get("http_status") != 200 or meta.get("response_url") != SERVICE:
                raise ValueError("Structurally captured outcome lacks complete HTTPS response evidence")
        elif outcome not in FAILURES:
            raise ValueError("Unknown terminal capture outcome")
        else:
            stopped = True
        outcomes[name] = outcome
    captured = sum(value == "captured_for_review" for value in outcomes.values())
    attempted = sum(value != "not_attempted" for value in outcomes.values())
    if (
        set(files) - allowed
        or type(manifest.get("attempted_count")) is not int
        or type(manifest.get("captured_count")) is not int
        or type(manifest.get("failed_or_not_attempted_count")) is not int
        or manifest.get("attempted_count") != attempted
        or manifest.get("captured_count") != captured
        or manifest.get("failed_or_not_attempted_count") != len(names) - captured
        or manifest.get("status") != ("captured_for_review" if captured == len(names) else "finished_with_failures")
        or ("rffe_results.csv" in files) != (captured > 0)
        or ("failed_catchments.csv" in files) != (captured < len(names))
    ):
        raise ValueError("Capture inventory or terminal counts disagree with attempted sequence")
    return outcomes
