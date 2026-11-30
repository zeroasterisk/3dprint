#!/usr/bin/env python3
"""Minimal zero-dependency CLI for OctoPrint REST API + webcam snapshots."""

import argparse
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

CONFIG_PATH = Path.home() / ".config" / "octopi" / "config.json"


def load_config():
    cfg = {"url": "http://octopi.local", "api_key": ""}
    if CONFIG_PATH.exists():
        try:
            cfg.update(json.loads(CONFIG_PATH.read_text()))
        except Exception:
            pass
    if os.environ.get("OCTOPI_URL"):
        cfg["url"] = os.environ["OCTOPI_URL"]
    if os.environ.get("OCTOPI_API_KEY"):
        cfg["api_key"] = os.environ["OCTOPI_API_KEY"]
    cfg["url"] = cfg["url"].rstrip("/")
    return cfg


def save_config(cfg):
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2) + "\n")
    os.chmod(CONFIG_PATH, 0o600)


def api_request(cfg, method, path, data=None, headers=None, timeout=15):
    url = cfg["url"] + path
    req_headers = {}
    if cfg.get("api_key"):
        req_headers["X-Api-Key"] = cfg["api_key"]
    if headers:
        req_headers.update(headers)
    body = None
    if isinstance(data, (dict, list)):
        body = json.dumps(data).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    elif isinstance(data, (bytes, bytearray)):
        body = bytes(data)
    req = urllib.request.Request(url, data=body, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            ct = resp.headers.get("Content-Type", "")
            if "application/json" in ct and raw:
                return resp.status, json.loads(raw.decode("utf-8"))
            return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw.decode("utf-8"))
        except Exception:
            return e.code, raw.decode("utf-8", errors="replace")


def cmd_auth(args, cfg):
    if args.key:
        cfg["api_key"] = args.key.strip()
        if args.url:
            cfg["url"] = args.url.rstrip("/")
        save_config(cfg)
        print(f"Saved API key to {CONFIG_PATH} for {cfg['url']}")
        return 0

    status, probe = api_request(cfg, "GET", "/plugin/appkeys/probe")
    if status != 204:
        print(f"AppKeys plugin probe failed (HTTP {status}): {probe}", file=sys.stderr)
        return 1

    payload = {"app": args.app}
    if args.user:
        payload["user"] = args.user
    status, resp = api_request(cfg, "POST", "/plugin/appkeys/request", data=payload)
    if status not in (200, 201) or not isinstance(resp, dict) or "app_token" not in resp:
        print(f"AppKeys request failed (HTTP {status}): {resp}", file=sys.stderr)
        return 1

    token = resp["app_token"]
    print(f"Authorization requested for '{args.app}'. Please click Allow in OctoPrint ({cfg['url']})...")
    sys.stdout.flush()

    deadline = time.time() + args.timeout
    while time.time() < deadline:
        st, poll = api_request(cfg, "GET", f"/plugin/appkeys/request/{token}")
        if st == 200 and isinstance(poll, dict) and poll.get("api_key"):
            cfg["api_key"] = poll["api_key"]
            save_config(cfg)
            print(f"Authorized! Saved API key to {CONFIG_PATH}")
            return 0
        if st == 404:
            print("Authorization denied or timed out in OctoPrint.", file=sys.stderr)
            return 1
        time.sleep(2)

    print("Timed out waiting for approval.", file=sys.stderr)
    return 1


def cmd_status(args, cfg):
    st_ver, ver = api_request(cfg, "GET", "/api/version")
    st_job, job = api_request(cfg, "GET", "/api/job")
    st_prn, prn = api_request(cfg, "GET", "/api/printer")
    out = {
        "url": cfg["url"],
        "version": ver if st_ver == 200 else {"http_status": st_ver, "error": ver},
        "printer": prn if st_prn == 200 else {"http_status": st_prn, "error": prn},
        "job": job if st_job == 200 else {"http_status": st_job, "error": job},
    }
    print(json.dumps(out, indent=2))
    return 0 if st_ver == 200 else 1


def cmd_files(args, cfg):
    st, data = api_request(cfg, "GET", "/api/files/local?recursive=true")
    print(json.dumps(data, indent=2))
    return 0 if st == 200 else 1


def cmd_upload(args, cfg):
    fpath = Path(args.file)
    if not fpath.is_file():
        print(f"File not found: {fpath}", file=sys.stderr)
        return 1
    boundary = f"----OctoPiBoundary{uuid.uuid4().hex}"
    parts = []

    def add_field(name, value):
        parts.append(
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'
            f"{value}\r\n".encode("utf-8")
        )

    add_field("select", "true" if (args.select or args.print_now) else "false")
    add_field("print", "true" if args.print_now else "false")
    if args.folder:
        add_field("path", args.folder)

    ctype = mimetypes.guess_type(fpath.name)[0] or "application/octet-stream"
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{fpath.name}"\r\n'
        f"Content-Type: {ctype}\r\n\r\n".encode("utf-8")
    )
    parts.append(fpath.read_bytes())
    parts.append(f"\r\n--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)

    st, data = api_request(
        cfg,
        "POST",
        "/api/files/local",
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        timeout=120,
    )
    print(json.dumps(data, indent=2) if isinstance(data, dict) else data)
    return 0 if st in (200, 201) else 1


def cmd_job(args, cfg):
    action = args.action
    if action == "pause":
        payload = {"command": "pause", "action": "pause"}
    elif action == "resume":
        payload = {"command": "pause", "action": "resume"}
    elif action == "cancel":
        payload = {"command": "cancel"}
    elif action == "start":
        payload = {"command": "start"}
    else:
        print(f"Unknown job action: {action}", file=sys.stderr)
        return 1
    st, data = api_request(cfg, "POST", "/api/job", data=payload)
    if st == 204:
        print(f"Job command '{action}' succeeded.")
        return 0
    print(f"HTTP {st}: {data}", file=sys.stderr)
    return 1


def cmd_snapshot(args, cfg):
    st, data = api_request(cfg, "GET", "/webcam/?action=snapshot", timeout=15)
    if st != 200 or not isinstance(data, bytes):
        print(f"Snapshot failed (HTTP {st}): {data}", file=sys.stderr)
        return 1
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"Saved snapshot ({len(data)} bytes) to {out}")
    return 0


def cmd_set_url(args, cfg):
    cfg["url"] = args.url.rstrip("/")
    save_config(cfg)
    print(f"Updated OctoPi URL to {cfg['url']} in {CONFIG_PATH}")
    return 0


def main():
    parser = argparse.ArgumentParser(description="OctoPrint REST API CLI")
    parser.add_argument("--url", help="Override OctoPi base URL")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_auth = sub.add_parser("auth", help="Request or save an OctoPrint API key")
    p_auth.add_argument("--key", help="Save an existing API key directly")
    p_auth.add_argument("--app", default="antigravity-cli", help="App name for AppKeys prompt")
    p_auth.add_argument("--user", default="alan", help="OctoPrint username")
    p_auth.add_argument("--timeout", type=int, default=120, help="Seconds to wait for approval")

    sub.add_parser("status", help="Show OctoPrint version, printer state, temps, and job")
    sub.add_parser("files", help="List local G-code files")

    p_up = sub.add_parser("upload", help="Upload a G-code file")
    p_up.add_argument("file", help="Path to .gcode file")
    p_up.add_argument("--folder", help="Optional target folder on OctoPi")
    p_up.add_argument("--select", action="store_true", help="Select file after upload")
    p_up.add_argument("--print", dest="print_now", action="store_true", help="Start printing immediately")

    p_job = sub.add_parser("job", help="Control active print job")
    p_job.add_argument("action", choices=["start", "pause", "resume", "cancel"])

    p_snap = sub.add_parser("snapshot", help="Download a webcam snapshot")
    p_snap.add_argument("output", help="Output JPEG path")

    p_url = sub.add_parser("set-url", help="Persist OctoPi base URL in config")
    p_url.add_argument("url", help="Base URL, e.g. http://octopi.local or http://octopi.<tailnet>.ts.net")

    args = parser.parse_args()
    cfg = load_config()
    if args.url:
        cfg["url"] = args.url.rstrip("/")

    dispatch = {
        "auth": cmd_auth,
        "status": cmd_status,
        "files": cmd_files,
        "upload": cmd_upload,
        "job": cmd_job,
        "snapshot": cmd_snapshot,
        "set-url": cmd_set_url,
    }
    sys.exit(dispatch[args.cmd](args, cfg))


if __name__ == "__main__":
    main()
