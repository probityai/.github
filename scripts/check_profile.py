"""Check that the organization profile names every tool once, says its limit, and links to live pages."""

from __future__ import annotations

import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

PROBITY = "https://github.com/probityai/probity/blob/main/packages/"
# Each tool a visitor can start with, and the page that explains it.
TOOLS = {name: f"{PROBITY}{name}/README.md" for name in (
    "probity-ratchet-cases", "probity-records", "probity-effects", "agent-evidence-verify",
    "probity-ratchet", "agent-evidence-mcp", "agent-evidence-a2a")}
TOOLS["agent-evidence-vectors"] = "https://github.com/probityai/agent-evidence-vectors"
# Every `](target)`, so the outer link of a badge (`[![alt](image)](target)`) is read as well as its image.
LINK = re.compile(r"\]\(([^\s)]+)\)")
# | the job | [`name`](page) and what it does | what it can't do |
ROW = re.compile(r"^\| ([^|]+) \| \[`([^`]+)`\]\(([^\s)]+)\)[^|]* \| ([^|]+) \|$", re.MULTILINE)
HOSTS = {"github.com", "raw.githubusercontent.com", "probityai.github.io", "probityai.org", "img.shields.io", "pypi.org"}
# The first example uses the current release. The separate version list stays checked.
INSTALL = re.compile(r"(?:bash|sh)\n(?:pip install probityai|uvx agent-evidence-vectors)\n")
# Every `name==X.Y.Z` pin in the page is held to the newest release on PyPI.
PIN = re.compile(r"\b([a-z][a-z0-9-]*)==(\d+\.\d+\.\d+)\b")


def _read_with_retry(request: Request, url: str, attempts: int = 4) -> bytes:
    """Read one link, retrying only gateway errors and network faults; a 4xx fails at once."""
    for attempt in range(attempts):
        try:
            with urlopen(request, timeout=30) as response:
                if response.status != 200:
                    raise ValueError(f"Link did not return HTTP 200: {url}")
                return response.read(1_048_577)
        except HTTPError as error:
            if error.code < 500 or attempt == attempts - 1:
                raise
        # A read that times out raises TimeoutError and a dropped connection raises
        # ConnectionError or http.client.HTTPException; none of them is a URLError, and
        # one slow pypi.org read failed run 44220207925 without a retry.
        except (URLError, OSError, HTTPException):
            if attempt == attempts - 1:
                raise
        time.sleep(2**attempt)
    raise AssertionError("unreachable")


def fetch(url: str) -> bytes:
    parts = urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in HOSTS or parts.username or parts.password:
        raise ValueError(f"Unapproved public link: {url}")
    request = Request(url, headers={"User-Agent": "Probity-profile-check"})
    data = _read_with_retry(request, url)
    if not data or len(data) > 1_048_576:
        raise ValueError(f"Empty or oversized public document: {url}")
    return data


def validate_profile(text: str, tools: dict[str, str]) -> list[str]:
    rows = ROW.findall(text)
    if len(rows) != len(tools) or {name: url for _, name, url, _ in rows} != tools:
        raise ValueError("The profile must give every tool one row, linked to its own page")
    if any(not job.strip() or not limit.strip() for job, _, _, limit in rows):
        raise ValueError("Every tool needs a job and what it can't do")
    links = LINK.findall(text)
    for url in links:
        parts = urlsplit(url)
        if parts.scheme != "https" or parts.hostname not in HOSTS or parts.username or parts.password:
            raise ValueError(f"Unapproved public link: {url}")
    if not INSTALL.match(text.partition("```")[2]):
        raise ValueError("The first code block must start with a versionless install of probityai or agent-evidence-vectors")
    for surface in ("start.html", "start.md", "llms.txt", "lab.html"):
        if f"https://probityai.org/agent-evidence-atlas/{surface}" not in links:
            raise ValueError(f"The public discovery link is missing: {surface}")
    return sorted(set(links))


def stale_pins(text: str, latest: dict[str, str]) -> list[str]:
    """Return every pinned package whose version is not the newest release."""
    return sorted({f"{name}=={version} (newest {latest[name]})"
                   for name, version in PIN.findall(text) if latest[name] != version})


def readback_target(url: str) -> str:
    """Read the pinned README bytes instead of GitHub's presentation HTML."""
    match = re.fullmatch(r"https://github.com/(probityai/[^/]+)/blob/([0-9a-f]{40})/((?:(?!\.{1,2}/)[A-Za-z0-9._-]+/)*README\.md)", url)
    if match:
        repository, commit, path = match.groups()
        return f"https://raw.githubusercontent.com/{repository}/{commit}/{path}"
    return url


def main() -> None:
    text = (Path(__file__).resolve().parents[1] / "profile/README.md").read_text()
    links = validate_profile(text, TOOLS)
    names = sorted({name for name, _ in PIN.findall(text)})
    latest = {name: json.loads(fetch(f"https://pypi.org/pypi/{name}/json"))["info"]["version"] for name in names}
    stale = stale_pins(text, latest)
    if stale:
        raise ValueError("Pins behind PyPI: " + ", ".join(stale))
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(fetch, map(readback_target, links)))
    print(f"Profile names all {len(TOOLS)} tools; {len(results)} public links read back.")


if __name__ == "__main__":
    main()
