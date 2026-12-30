"""Mutation controls for the public navigation contract."""

import importlib.util
import unittest
from unittest import mock
from urllib.error import HTTPError
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_profile", ROOT / "scripts/check_profile.py")
CHECK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECK)


class ProfileControls(unittest.TestCase):
    def setUp(self):
        self.tools = {f"tool-{n}": f"https://github.com/probityai/tool-{n}/blob/{'a' * 40}/README.md"
                      for n in range(8)}
        self.rows = [f"| Job {name} | [`{name}`]({url}): what it does | What it can't do |"
                     for name, url in self.tools.items()]
        self.front_door = "\n".join(f"[{name}](https://probityai.org/agent-evidence-atlas/{name})"
                                     for name in ("start.html", "start.md", "llms.txt", "lab.html"))
        self.install = "```bash\nuvx agent-evidence-vectors\n```"
        self.text = self.install + "\n" + "\n".join(self.rows) + "\n" + self.front_door

    def test_complete_profile(self):
        self.assertEqual(len(CHECK.validate_profile(self.text, self.tools)), 12)

    def test_a_new_tool_needs_no_fixed_count(self):
        url = f"https://github.com/probityai/tool-8/blob/{'a' * 40}/README.md"
        text = self.text + f"\n| Job 8 | [`tool-8`]({url}): what it does | A limit |"
        self.assertEqual(len(CHECK.validate_profile(text, {**self.tools, "tool-8": url})), 13)

    def test_probityai_install_opens_the_profile(self):
        text = self.text.replace(self.install, "```sh\npip install probityai\nprobityai verify case.json\n```")
        self.assertEqual(len(CHECK.validate_profile(text, self.tools)), 12)

    def test_versioned_install_refuses(self):
        for install in ("```sh\npip install probityai==0.1.0\n```", "```sh\nuvx agent-evidence-vectors==0.18.0\n```"):
            with self.subTest(install=install), self.assertRaisesRegex(
                ValueError, "^The first code block must start with a versionless install of probityai or agent-evidence-vectors$"
            ):
                CHECK.validate_profile(self.text.replace(self.install, install), self.tools)

    def test_earlier_example_cannot_hide_a_bad_first_install(self):
        prefix = "```sh\npip install probityai==0.1.0\n```\n"
        with self.assertRaisesRegex(ValueError, "^The first code block must start with a versionless install"):
            CHECK.validate_profile(prefix + self.text, self.tools)

    def test_legacy_discovery_host_does_not_replace_canonical_links(self):
        stale = self.text.replace("https://probityai.org/", "https://probityai.github.io/")
        with self.assertRaisesRegex(ValueError, "^The public discovery link is missing: start[.]html$"):
            CHECK.validate_profile(stale, self.tools)

    def test_stale_pins_are_listed(self):
        text = "pip install probityai==0.1.0 and probity-ratchet==0.1.2 and agent-evidence-vectors==0.26.0"
        latest = {"probityai": "0.1.0", "probity-ratchet": "0.2.1", "agent-evidence-vectors": "0.26.0"}
        self.assertEqual(CHECK.stale_pins(text, latest), ["probity-ratchet==0.1.2 (newest 0.2.1)"])
        self.assertEqual(CHECK.stale_pins("probityai==0.1.0", {"probityai": "0.1.0"}), [])

    def test_a_tool_without_a_job_or_a_limit_refuses(self):
        for old, new in (("Job tool-0", " "), ("What it can't do |", "  |")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text.replace(old, new, 1), self.tools)

    def test_missing_duplicate_and_extra_tools_refuse(self):
        for text in (self.text.replace(self.rows[0], ""),
                     self.text.replace(self.rows[0], self.rows[1]), self.text + "\n" + self.rows[0]):
            with self.subTest(text=text), self.assertRaises(ValueError):
                CHECK.validate_profile(text, self.tools)

    def test_changed_tool_or_page_refuses(self):
        for old, new in (("`tool-0`", "`other`"), ("a" * 40, "b" * 40)):
            with self.subTest(field=old), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text.replace(old, new, 1), self.tools)

    def test_discovery_surface_required(self):
        for name in ("start.html", "start.md", "llms.txt", "lab.html"):
            with self.subTest(surface=name), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text.replace(name, "missing"), self.tools)

    def test_supported_install_required(self):
        for install in ("", "```bash\nuvx other-package\n```",
                        "```bash\nuvx agent-evidence-vectors==latest\n```",
                        "```bash\npip install agent-evidence-vectors\n```"):
            with self.subTest(install=install), self.assertRaisesRegex(
                ValueError, "^The first code block must start with a versionless install of probityai or agent-evidence-vectors$"
            ):
                CHECK.validate_profile(self.text.replace(self.install, install), self.tools)

    def test_badge_host_is_allowed(self):
        badge = "[![v](https://img.shields.io/pypi/v/agent-evidence-vectors.svg)](https://github.com/probityai/x)"
        self.assertEqual(len(CHECK.validate_profile(self.text + "\n" + badge, self.tools)), 14)

    def test_badge_outer_link_is_checked(self):
        badge = "[![v](https://img.shields.io/pypi/v/x.svg)](https://example.com/elsewhere)"
        with self.assertRaises(ValueError):
            CHECK.validate_profile(self.text + "\n" + badge, self.tools)

    def test_nonpublic_or_authenticated_links_refuse(self):
        for url in ("http://github.com/probityai", "https://example.com/private", "file:///tmp/data",
                    "https://user@github.com/probityai", "https://github.com.evil.example/path"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text + f"\n[extra]({url})", self.tools)

    def test_only_exact_source_urls_map_to_raw_bytes(self):
        source = self.tools["tool-0"]
        self.assertEqual(CHECK.readback_target(source), source.replace("github.com/", "raw.githubusercontent.com/").replace("/blob/", "/"))
        for url in (source.replace("a" * 40, "main"), "https://probityai.org/agent-evidence-atlas/start.md"):
            self.assertEqual(CHECK.readback_target(url), url)

    def test_monorepo_directory_readmes_map_to_raw_bytes(self):
        nested = f"https://github.com/probityai/agent-evidence-vectors/blob/{'b' * 40}/packages/vocabulary/README.md"
        self.assertEqual(
            CHECK.readback_target(nested),
            f"https://raw.githubusercontent.com/probityai/agent-evidence-vectors/{'b' * 40}/packages/vocabulary/README.md",
        )
        traversal = nested.replace("packages/vocabulary", "../vocabulary")
        self.assertEqual(CHECK.readback_target(traversal), traversal)



class ReadRetry(unittest.TestCase):
    """A slow or dropped read is retried; a 4xx is not (run 44220207925 timed out once and failed)."""

    class _Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self, limit):
            return b"ok"

    def _read(self, faults):
        calls = []

        def fake_urlopen(request, timeout):
            calls.append(1)
            if faults:
                raise faults.pop(0)
            return self._Response()

        with mock.patch.object(CHECK, "urlopen", fake_urlopen), mock.patch.object(CHECK.time, "sleep"):
            return CHECK._read_with_retry(CHECK.Request("https://pypi.org/x"), "https://pypi.org/x"), len(calls)

    def test_read_timeout_is_retried(self):
        self.assertEqual(self._read([TimeoutError("The read operation timed out")]), (b"ok", 2))

    def test_dropped_connection_is_retried(self):
        self.assertEqual(self._read([ConnectionResetError(), CHECK.HTTPException()]), (b"ok", 3))

    def test_timeouts_on_every_attempt_fail(self):
        with self.assertRaises(TimeoutError):
            self._read([TimeoutError()] * 4)

    def test_client_error_fails_at_once(self):
        with self.assertRaises(HTTPError):
            self._read([HTTPError("https://pypi.org/x", 404, "Not Found", {}, None)])


if __name__ == "__main__":
    unittest.main()
