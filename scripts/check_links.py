"""Check Markdown links throughout the repo. Use --external for web endpoints."""

import argparse
import html
import posixpath
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import unquote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(
    r"""(?:\]\(<?|(?:href|src|srcset)=["']|^\[[^\]]+\]:\s+|<(?=https?://))([^"'<>\s)]+)"""
)


def lines(path: str):
    """Skip fenced examples and inline code while keeping link labels intact."""
    fence = False
    for line_no, line in enumerate((ROOT / path).read_text().splitlines(), start=1):
        if line.lstrip().startswith(("```", "~~~")):
            fence = not fence
        elif not fence:
            yield line_no, re.sub(r"`([^`]+)`", r"\1", line)


@cache
def anchors(path: str) -> set[str]:
    found = set()
    for _, line in lines(path):
        if not re.match(r"^#{1,6}\s+", line):
            continue
        title = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", line.lstrip("# ").strip())
        slug = re.sub(r"[^\w -]", "", html.unescape(title).lower()).replace(" ", "-")
        candidate = slug
        index = 1
        while candidate in found:
            candidate = f"{slug}-{index}"
            index += 1
        found.add(candidate)
    return found


def probe(url: str) -> str:
    """Use GET since some sites reject HEAD. Never download whole recordings."""
    request = Request(url, headers={"User-Agent": "Noha documentation link check"})
    for attempt in range(2):
        try:
            with urlopen(request, timeout=15) as response:
                response.read(1)
                return str(response.status)
        except HTTPError as error:
            return str(error.code)
        except (HTTPException, OSError, ValueError) as error:
            if attempt:
                return str(error)
    raise AssertionError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", action="store_true", help="Request public HTTP(S) URLs")
    parser.add_argument(
        "--localhost",
        type=int,
        nargs=2,
        metavar=("WEB_PORT", "ENGINE_PORT"),
        help="Test localhost example paths against a running web app and engine",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args()
    # Compare Git paths, including spelling and case, even on macOS.
    files = set(
        subprocess.check_output(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=ROOT,
            text=True,
        ).splitlines()
    )
    # The web app symlinks several source documents as downloadable evidence.
    # Validate each against its source directory, where its relative links resolve.
    docs = sorted(
        p
        for p in files
        if p.endswith(".md") and (ROOT / p).is_file() and not (ROOT / p).is_symlink()
    )
    remote = {}
    loopback = {}
    local = failures = examples = 0
    for path in docs:
        for number, line in lines(path):
            for link in LINK.findall(line):
                result = urlsplit(html.unescape(link))
                if result.hostname in {"localhost", "127.0.0.1"}:
                    examples += 1
                    if args.localhost:
                        web, engine = args.localhost
                        port = engine if result.port == 8787 else web
                        url = result._replace(
                            scheme="http", netloc=f"127.0.0.1:{port}", fragment=""
                        ).geturl()
                        loopback.setdefault(url, f"{path}:{number}")
                    continue
                if result.scheme in {"http", "https"}:
                    remote.setdefault(result._replace(fragment="").geturl(), f"{path}:{number}")
                    continue
                local += 1
                dest = path
                if result.path:
                    dest = posixpath.normpath(
                        posixpath.join(posixpath.dirname(path), unquote(result.path))
                    )
                if dest not in files or not (ROOT / dest).is_file():
                    if any(item.startswith(dest + "/") for item in files):
                        continue
                    reason = "missing path"
                elif (
                    result.fragment
                    and dest.endswith(".md")
                    and unquote(result.fragment) not in anchors(dest)
                ):
                    reason = "missing heading"
                else:
                    continue
                print(f"{path}:{number} {reason} {link}")
                failures += 1
    print(
        f"{len(docs)} documents, {local} local links, {failures} local errors, "
        f"{examples} localhost examples, {len(remote)} unique web URLs."
    )
    probes = loopback | (remote if args.external else {})
    if probes:
        codes = Counter()
        with ThreadPoolExecutor(max_workers=6) as pool:
            for url, status in zip(probes, pool.map(probe, probes), strict=True):
                codes[status] += 1
                failed = not (status.isdigit() and 200 <= int(status) < 300)
                failures += failed
                if args.verbose or failed:
                    print(f"{probes[url]} {status} {url}", flush=True)
        print(dict(codes))
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
