#!/usr/bin/env python3
"""Zero-dependency OctoPrint CLI: status, webcam, upload, job, purge, gcode, history, and real gyroid-aware ETA."""

import argparse
import datetime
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
    print(f"Authorization requested for '{args.app}'. Click Allow in OctoPrint ({cfg['url']})...")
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


def cmd_history(args, cfg):
    st, data = api_request(cfg, "GET", "/api/files/local?recursive=true")
    if st != 200 or not isinstance(data, dict):
        print(f"Failed to fetch files (HTTP {st}): {data}", file=sys.stderr)
        return 1

    rows = []

    def walk(entries):
        for c in entries:
            if c.get("type") == "folder":
                walk(c.get("children") or [])
                continue
            if args.folder and not str(c.get("path", "")).startswith(args.folder.rstrip("/") + "/"):
                continue
            p = c.get("prints") or {}
            last = p.get("last") or {}
            ts = last.get("date") or 0
            dt = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M") if ts else "never"
            pt = last.get("printTime") or 0
            dur = f"{pt / 3600:.2f}h" if pt else "-"
            rows.append((ts, dt, p.get("success", 0), p.get("failure", 0), dur, c.get("path", c.get("name"))))

    walk(data.get("files") or [])
    for r in sorted(rows, reverse=True)[: args.limit]:
        print(f"{r[1]} | ok={r[2]} fail={r[3]} | {r[4]:>6} | {r[5]}")
    return 0


def cmd_eta(args, cfg):
    """Compute true layer & gyroid-immune ETA by matching OctoPi filepos against local G-code."""
    gcode_path = Path(args.gcode)
    if not gcode_path.is_file():
        print(f"G-code file not found: {gcode_path}", file=sys.stderr)
        return 1
    st, job = api_request(cfg, "GET", "/api/job")
    if st != 200 or not isinstance(job, dict):
        print(f"Failed to query job (HTTP {st}): {job}", file=sys.stderr)
        return 1

    prog = job.get("progress") or {}
    filepos = prog.get("filepos") or 0
    real_elapsed = prog.get("printTime") or 0
    state = job.get("state", "Unknown")

    data = gcode_path.read_bytes()
    pos = 0
    layers = []
    last_t = 0.0
    total_layers = 0
    for line in data.splitlines(True):
        if line.startswith(b";LAYER:"):
            try:
                num = int(line.decode().strip().split(":")[1])
                layers.append((pos, num, last_t))
                total_layers = max(total_layers, num + 1)
            except Exception:
                pass
        elif line.startswith(b";TIME_ELAPSED:"):
            try:
                last_t = float(line.decode().split(":")[1])
            except Exception:
                pass
        pos += len(line)

    total_slicer_t = last_t
    cur_layer = 0
    cura_elapsed = 0.0
    for i, (bpos, lnum, t_start) in enumerate(layers):
        if bpos <= filepos:
            cur_layer = lnum
            next_bpos = layers[i + 1][0] if i + 1 < len(layers) else len(data)
            next_t = layers[i + 1][2] if i + 1 < len(layers) else total_slicer_t
            frac = min(1.0, max(0.0, (filepos - bpos) / max(1, next_bpos - bpos)))
            cura_elapsed = t_start + frac * (next_t - t_start)

    pct_time = (cura_elapsed / total_slicer_t * 100.0) if total_slicer_t > 0 else 0.0
    scale = (real_elapsed / cura_elapsed) if cura_elapsed > 300 else 1.05
    scale = min(1.5, max(0.85, scale))
    rem_sec = max(0.0, (total_slicer_t - cura_elapsed) * scale)
    eta_dt = datetime.datetime.now() + datetime.timedelta(seconds=rem_sec)

    print(
        json.dumps(
            {
                "state": state,
                "layer": f"{cur_layer}/{total_layers}",
                "true_progress_pct": round(pct_time, 1),
                "real_elapsed_min": round(real_elapsed / 60.0, 1),
                "slicer_elapsed_min": round(cura_elapsed / 60.0, 1),
                "slicer_total_hr": round(total_slicer_t / 3600.0, 2),
                "est_remaining_hr": round(rem_sec / 3600.0, 2),
                "est_finish_local": eta_dt.strftime("%Y-%m-%d %H:%M"),
            },
            indent=2,
        )
    )
    return 0


def _infer_spool_from_filename(name):
    import re
    tokens = set(re.findall(r"[a-z0-9]+", name.lower()))
    if tokens & {"tan", "sand", "beige"}:
        return ("tan_sand", "Tan / Sand PLA (light beige/off-white)")
    if "orange" in tokens:
        return ("orange", "Orange PLA")
    if "silk" in tokens and (tokens & {"yellow", "green"}):
        return ("silk_yellow_green", "Silk Two-Tone Yellow/Green PLA")
    if "green" in tokens:
        return ("dark_green", "Green PLA")
    if "black" in tokens:
        return ("black", "Black PLA")
    if tokens & {"white", "ivory"}:
        return ("white", "White / Ivory PLA")
    if tokens & {"red", "crimson"}:
        return ("bright_red", "Bright Red PLA")
    if tokens & {"blue", "navy"}:
        return ("matte_blue", "Matte Blue PLA")
    if tokens & {"silver", "grey", "gray"}:
        return ("silver_grey", "Silver/Grey PLA")
    if tokens & {"silk", "gold", "yellow"}:
        return ("silk_gold", "Silk Gold / Yellow PLA")
    return ("", "")


def _send_octoguard_handoff(cfg, filename, spool_override=""):
    """Best-effort, non-blocking POST /v1/jobs/handoff before starting a print so OctoGuard enters Driver mode."""
    og_url = os.environ.get("OCTOGUARD_URL") or cfg.get("octoguard_url", "")
    og_tok = os.environ.get("OCTOGUARD_A2A_TOKEN") or cfg.get("octoguard_token", "")
    og_cfg_path = Path.home() / ".config" / "octoguard" / "config.json"
    if (not og_url or not og_tok) and og_cfg_path.exists():
        try:
            og_cfg = json.loads(og_cfg_path.read_text())
            og_url = og_url or og_cfg.get("url", "")
            og_tok = og_tok or og_cfg.get("token", "")
        except Exception:
            pass
    if not og_url or not og_tok:
        return
    code, desc = _infer_spool_from_filename(spool_override or filename)
    if spool_override and not code:
        code, desc = spool_override.strip().lower().replace(" ", "_"), spool_override.strip()
    payload = {
        "actor": "octopi_cli",
        "source": "octopi_upload_print",
        "file": filename,
        "ttl_sec": 180,
        "notes": "Pre-start Driver handoff from octopi.py upload --print",
    }
    if code:
        payload["spool_id"] = code
        payload["spool_desc"] = desc
    req = urllib.request.Request(
        og_url.rstrip("/") + "/v1/jobs/handoff",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {og_tok}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=2.5) as resp:
            if resp.status == 200:
                print(
                    f"[octoguard] Driver handoff registered: file={filename} spool={code or 'inferred'} (ttl=180s)",
                    file=sys.stderr,
                )
    except Exception as exc:
        print(f"[octoguard] Driver handoff skipped: {exc}", file=sys.stderr)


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

    # Register Driver handoff BEFORE starting the print so OctoGuard owns Layer 0 with zero race condition!
    if args.print_now:
        _send_octoguard_handoff(cfg, fpath.name, getattr(args, "spool", "") or "")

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


def cmd_gcode(args, cfg):
    st, data = api_request(cfg, "POST", "/api/printer/command", data={"commands": args.commands})
    if st == 204:
        print(f"Sent {len(args.commands)} G-code command(s).")
        return 0
    print(f"HTTP {st}: {data}", file=sys.stderr)
    return 1


def cmd_purge(args, cfg):
    """Safe front-left Z70 nozzle purge (heats, extrudes slowly, retracts, cools off)."""
    cmds = [
        f"M104 S{args.temp}",
        "G91",
        f"G1 Z{args.z_lift} F600",
        "G90",
        "G1 X25 Y25 F3000",
        f"M109 S{args.temp}",
        "M83",
        f"G1 E{args.amount} F180",
        "G1 E-2 F1500",
        "M82",
    ]
    if not args.keep_hot:
        cmds.append("M104 S0")
    st, data = api_request(cfg, "POST", "/api/printer/command", data={"commands": cmds})
    if st == 204:
        print(f"Purge queued: Z+{args.z_lift}, {args.temp}C, E{args.amount}mm (keep_hot={args.keep_hot}).")
        return 0
    print(f"HTTP {st}: {data}", file=sys.stderr)
    return 1


def cmd_present(args, cfg):
    """Lift Z and slide bed forward out from under the gantry for an unobstructed webcam view."""
    cmds = ["G91", "G1 Z15 F600", "G90", "G1 X0 Y260 F1500"]
    st, data = api_request(cfg, "POST", "/api/printer/command", data={"commands": cmds})
    if st == 204:
        print("Presented bed forward (Z+15, X0 Y260).")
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
    sub.add_parser("files", help="List local G-code files (raw JSON)")

    p_hist = sub.add_parser("history", help="Show sorted print history table")
    p_hist.add_argument("--folder", default="alan", help="Filter by OctoPi folder (empty for all)")
    p_hist.add_argument("--limit", type=int, default=15, help="Max rows")

    p_eta = sub.add_parser("eta", help="Compute true layer & gyroid-immune ETA using local G-code")
    p_eta.add_argument("gcode", help="Path to local .gcode matching the active OctoPi job")

    p_up = sub.add_parser("upload", help="Upload a G-code file")
    p_up.add_argument("file", help="Path to .gcode file")
    p_up.add_argument("--folder", default="alan", help="Target folder on OctoPi (default: alan)")
    p_up.add_argument("--select", action="store_true", help="Select file after upload")
    p_up.add_argument("--print", dest="print_now", action="store_true", help="Start printing immediately")
    p_up.add_argument("--spool", default="", help="Optional spool color override for OctoGuard mandate sync")

    p_job = sub.add_parser("job", help="Control active print job")
    p_job.add_argument("action", choices=["start", "pause", "resume", "cancel"])

    p_gc = sub.add_parser("gcode", help="Send raw Marlin G-code command(s)")
    p_gc.add_argument("commands", nargs="+", help="One or more G-code commands")

    p_purge = sub.add_parser("purge", help="Safe front-left Z-lifted nozzle purge")
    p_purge.add_argument("--temp", type=int, default=220, help="Purge nozzle temp in C (default: 220)")
    p_purge.add_argument("--amount", type=int, default=50, help="Filament mm to extrude (default: 50)")
    p_purge.add_argument("--z-lift", type=int, default=70, help="Relative Z lift mm (default: 70)")
    p_purge.add_argument("--keep-hot", action="store_true", help="Keep hotend heated after purge")

    p_snap = sub.add_parser("snapshot", help="Download a webcam snapshot")
    p_snap.add_argument("output", help="Output JPEG path")

    sub.add_parser("present", help="Lift Z+15 and slide bed forward for unobstructed webcam view")

    p_url = sub.add_parser("set-url", help="Persist OctoPi base URL in config")
    p_url.add_argument("url", help="Base URL, e.g. http://octopi.local")

    args = parser.parse_args()
    cfg = load_config()
    if args.url:
        cfg["url"] = args.url.rstrip("/")

    dispatch = {
        "auth": cmd_auth,
        "status": cmd_status,
        "files": cmd_files,
        "history": cmd_history,
        "eta": cmd_eta,
        "upload": cmd_upload,
        "job": cmd_job,
        "gcode": cmd_gcode,
        "purge": cmd_purge,
        "present": cmd_present,
        "snapshot": cmd_snapshot,
        "set-url": cmd_set_url,
    }
    sys.exit(dispatch[args.cmd](args, cfg))


if __name__ == "__main__":
    main()
