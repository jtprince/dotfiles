#!/usr/bin/env python3
"""List the tracks of a public Spotify playlist without logging in.

Primary source is the public embed page, which carries the playlist as JSON
(about 100 tracks at most). If the playlist is longer and SPOTIFY_CLIENT_ID /
SPOTIFY_CLIENT_SECRET are set, the Web API supplies the full list. --details
adds album and release date from each track's public page.

Exit codes: 0 full list, 3 partial list (truncated), 1 nothing obtained.
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# A bare UA gets server-rendered pages with meta tags (song count, album).
# A full browser UA gets the JavaScript shell without them.
UA = "Mozilla/5.0"
ID_RE = re.compile(r"^[A-Za-z0-9]{22}$")
NEXT_DATA_RE = re.compile(
    r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', re.S
)


def warn(msg: str) -> None:
    print(f"spotify_playlist: {msg}", file=sys.stderr)


def parse_playlist_id(arg: str) -> str:
    arg = arg.strip()
    if arg.startswith("spotify:playlist:"):
        pid = arg.split(":")[-1]
    elif "spotify.com" in arg:
        path = urllib.parse.urlparse(arg).path
        m = re.search(r"/playlist/([A-Za-z0-9]+)", path)
        pid = m.group(1) if m else ""
    else:
        pid = arg
    if not ID_RE.match(pid):
        raise SystemExit(f"spotify_playlist: not a Spotify playlist id or link: {arg!r}")
    return pid


def get(url: str, headers: dict[str, str] | None = None, data: bytes | None = None) -> str:
    """Fetch with urllib; on a TLS certificate error (e.g. a TLS-inspecting
    proxy whose CA is only in the system keychain), retry with curl."""
    hdrs = {"User-Agent": UA, **(headers or {})}
    req = urllib.request.Request(url, data=data, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.read().decode("utf-8", "replace")
    except urllib.error.URLError as e:
        if not isinstance(e.reason, ssl.SSLError) or not shutil.which("curl"):
            raise
    cmd = ["curl", "-sSfL", "--max-time", "20", url]
    for k, v in hdrs.items():
        cmd += ["-H", f"{k}: {v}"]
    if data is not None:
        cmd += ["--data-binary", "@-"]
    proc = subprocess.run(cmd, input=data, capture_output=True)
    if proc.returncode != 0:
        raise urllib.error.URLError(f"curl: {proc.stderr.decode().strip()}")
    return proc.stdout.decode("utf-8", "replace")


def meta(page: str, name: str) -> str | None:
    m = re.search(rf'<meta (?:name|property)="{re.escape(name)}" content="([^"]*)"', page)
    return html.unescape(m.group(1)) if m else None


def from_embed(pid: str) -> dict:
    page = get(f"https://open.spotify.com/embed/playlist/{pid}")
    m = NEXT_DATA_RE.search(page)
    if not m:
        raise RuntimeError("embed page has no __NEXT_DATA__ block (format changed?)")
    data = json.loads(m.group(1))
    entity = data.get("props", {}).get("pageProps", {}).get("state", {}).get("data", {}).get("entity")
    if not entity:
        raise RuntimeError("embed page has no playlist entity (private, deleted, or format changed)")
    tracks = []
    for i, t in enumerate(entity.get("trackList", []), 1):
        tid = t.get("uri", "").split(":")[-1]
        tracks.append(
            {
                "position": i,
                "title": t.get("title"),
                "artists": [a.strip() for a in (t.get("subtitle") or "").split(", ") if a.strip()],
                "track_id": tid,
                "uri": t.get("uri"),
                "url": f"https://open.spotify.com/track/{tid}" if tid else None,
                "duration_ms": t.get("duration"),
                "explicit": t.get("isExplicit"),
                "preview_url": (t.get("audioPreview") or {}).get("url"),
            }
        )
    authors = entity.get("authors") or []
    owner = authors[0].get("name") if authors and isinstance(authors[0], dict) else entity.get("subtitle")
    return {"name": entity.get("name") or entity.get("title"), "owner": owner, "tracks": tracks}


def declared_total(pid: str) -> int | None:
    try:
        count = meta(get(f"https://open.spotify.com/playlist/{pid}"), "music:song_count")
        return int(count) if count else None
    except (urllib.error.URLError, ValueError, TimeoutError) as e:
        warn(f"could not read declared track count: {e}")
        return None


def from_web_api(pid: str, cid: str, secret: str) -> list[dict]:
    auth = base64.b64encode(f"{cid}:{secret}".encode()).decode()
    token = json.loads(
        get(
            "https://accounts.spotify.com/api/token",
            headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
            data=b"grant_type=client_credentials",
        )
    )["access_token"]
    fields = "next,items(track(name,id,uri,duration_ms,explicit,preview_url,external_ids,album(name,id,release_date),artists(name)))"
    url = f"https://api.spotify.com/v1/playlists/{pid}/tracks?limit=100&fields={urllib.parse.quote(fields)}"
    tracks: list[dict] = []
    while url:
        page = json.loads(get(url, headers={"Authorization": f"Bearer {token}"}))
        for item in page.get("items", []):
            t = item.get("track") or {}
            if not t.get("id"):
                continue  # local files and removed tracks
            album = t.get("album") or {}
            tracks.append(
                {
                    "position": len(tracks) + 1,
                    "title": t.get("name"),
                    "artists": [a.get("name") for a in t.get("artists", [])],
                    "track_id": t["id"],
                    "uri": t.get("uri"),
                    "url": f"https://open.spotify.com/track/{t['id']}",
                    "duration_ms": t.get("duration_ms"),
                    "explicit": t.get("explicit"),
                    "preview_url": t.get("preview_url"),
                    "album": album.get("name"),
                    "album_url": f"https://open.spotify.com/album/{album['id']}" if album.get("id") else None,
                    "release_date": album.get("release_date"),
                    "isrc": (t.get("external_ids") or {}).get("isrc"),
                }
            )
        url = page.get("next")
    return tracks


def add_details(tracks: list[dict], delay: float) -> None:
    for t in tracks:
        if t.get("album") or not t.get("url"):
            continue
        try:
            page = get(t["url"])
        except (urllib.error.URLError, TimeoutError) as e:
            warn(f"details failed for {t['track_id']}: {e}")
            continue
        desc = meta(page, "og:description") or ""
        parts = [p.strip() for p in desc.split("·")]
        # og:description is "<artists> · <album> · Song · <year>"
        if len(parts) >= 3 and parts[2] == "Song":
            t["album"] = parts[1]
        t["album_url"] = meta(page, "music:album")
        t["release_date"] = meta(page, "music:release_date")
        time.sleep(delay)


def render(result: dict, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(result, indent=2, ensure_ascii=False)
    tracks = result["tracks"]
    if fmt == "tsv":
        cols = ["position", "title", "artists", "album", "release_date", "track_id", "isrc"]
        rows = ["\t".join(cols)]
        for t in tracks:
            rows.append(
                "\t".join(
                    "; ".join(t[c]) if c == "artists" else str(t.get(c) or "") for c in cols
                )
            )
        return "\n".join(rows)
    has_album = any(t.get("album") for t in tracks)
    head = f"**{result['name']}** by {result['owner']} ({result['returned']}"
    head += f" of {result['declared_total']} tracks)" if result["declared_total"] else " tracks)"
    lines = [head, "", "| # | Title | Artists |" + (" Album |" if has_album else "") + " Track |"]
    lines.append("|---|---|---|" + ("---|" if has_album else "") + "---|")
    for t in tracks:
        esc = lambda s: (s or "").replace("|", "\\|")
        row = f"| {t['position']} | {esc(t['title'])} | {esc(', '.join(t['artists']))} |"
        if has_album:
            row += f" {esc(t.get('album'))} |"
        row += f" [{t['track_id']}]({t['url']}) |"
        lines.append(row)
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("playlist", help="playlist URL, spotify:playlist: URI, or 22-character id")
    ap.add_argument("--details", action="store_true", help="add album and release date (one request per track)")
    ap.add_argument("--format", choices=["json", "tsv", "md"], default="json")
    ap.add_argument("--delay", type=float, default=0.15, help="seconds between --details requests")
    args = ap.parse_args()

    pid = parse_playlist_id(args.playlist)
    result = {
        "name": None,
        "owner": None,
        "playlist_id": pid,
        "url": f"https://open.spotify.com/playlist/{pid}",
        "declared_total": None,
        "returned": 0,
        "truncated": False,
        "source": None,
        "tracks": [],
    }

    try:
        embed = from_embed(pid)
        result.update(name=embed["name"], owner=embed["owner"], tracks=embed["tracks"], source="embed")
    except (urllib.error.URLError, RuntimeError, json.JSONDecodeError, TimeoutError) as e:
        warn(f"embed page failed: {e}")

    result["declared_total"] = declared_total(pid)
    total = result["declared_total"]
    short = total is not None and len(result["tracks"]) < total

    if short or not result["tracks"]:
        cid, secret = os.environ.get("SPOTIFY_CLIENT_ID"), os.environ.get("SPOTIFY_CLIENT_SECRET")
        if cid and secret:
            try:
                api_tracks = from_web_api(pid, cid, secret)
                if len(api_tracks) > len(result["tracks"]):
                    result.update(tracks=api_tracks, source="web-api")
            except (urllib.error.URLError, KeyError, json.JSONDecodeError, TimeoutError) as e:
                warn(f"Web API failed: {e}")
        elif short:
            warn(
                f"embed returned {len(result['tracks'])} of {total} tracks; set SPOTIFY_CLIENT_ID "
                "and SPOTIFY_CLIENT_SECRET (developer.spotify.com app) for the full list"
            )

    if args.details and result["tracks"]:
        add_details(result["tracks"], args.delay)

    result["returned"] = len(result["tracks"])
    result["truncated"] = total is not None and result["returned"] < total
    if not result["tracks"]:
        print(render(result, "json"))
        warn("no tracks obtained (playlist may be private or deleted, or Spotify changed its pages)")
        return 1
    print(render(result, args.format))
    return 3 if result["truncated"] else 0


if __name__ == "__main__":
    sys.exit(main())
