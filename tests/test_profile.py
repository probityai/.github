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
        self.catalog = {"components": [
            {"id": f"tool-{n}", "task": f"Task {n}", "display_name": f"Tool {n}",
             "docs_url": f"https://github.com/probityai/tool-{n}/blob/{'a' * 40}/README.md"}
            for n in range(8)
        ]}
        self.rows = [f"| {item['task']} | [{item['display_name']}]({item['docs_url']}) |"
                     for item in self.catalog["components"]]
        self.front_door = "\n".join(f"[{name}](https://probityai.org/agent-evidence-atlas/{name})"
                                     for name in ("start.html", "start.md", "llms.txt", "lab.html"))
        self.install = "```bash\nuvx agent-evidence-vectors\n```"
        self.text = self.install + "\n" + "\n".join(self.rows) + "\n" + self.front_door

    def test_complete_profile(self):
        self.assertEqual(len(CHECK.validate_profile(self.text, self.catalog)), 12)

    def test_reviewed_component_growth_needs_no_fixed_count(self):
        item = {"id": "tool-8", "task": "Task 8", "display_name": "Tool 8",
                "docs_url": f"https://github.com/probityai/tool-8/blob/{'a' * 40}/README.md"}
        catalog = {"components": [*self.catalog["components"], item]}
        text = self.text + f"\n| {item['task']} | [{item['display_name']}]({item['docs_url']}) |"
        self.assertEqual(len(CHECK.validate_profile(text, catalog)), 13)

    def test_probityai_install_opens_the_profile(self):
        text = self.text.replace(self.install, "```sh\npip install probityai\nprobityai verify case.json\n```")
        self.assertEqual(len(CHECK.validate_profile(text, self.catalog)), 12)

    def test_versioned_install_refuses(self):
        for install in ("```sh\npip install probityai==0.1.0\n```", "```sh\nuvx agent-evidence-vectors==0.18.0\n```"):
            with self.subTest(install=install), self.assertRaisesRegex(
                ValueError, "^The first code block must start with a versionless install of probityai or agent-evidence-vectors$"
            ):
                CHECK.validate_profile(self.text.replace(self.install, install), self.catalog)

    def test_earlier_example_cannot_hide_a_bad_first_install(self):
        prefix = "```sh\npip install probityai==0.1.0\n```\n"
        with self.assertRaisesRegex(ValueError, "^The first code block must start with a versionless install"):
            CHECK.validate_profile(prefix + self.text, self.catalog)

    def test_legacy_discovery_host_does_not_replace_canonical_links(self):
        stale = self.text.replace("https://probityai.org/", "https://probityai.github.io/")
        with self.assertRaisesRegex(ValueError, "^The public discovery link is missing: start[.]html$"):
            CHECK.validate_profile(stale, self.catalog)

    def test_stale_pins_are_listed(self):
        text = "pip install probityai==0.1.0 and probity-ratchet==0.1.2 and agent-evidence-vectors==0.26.0"
        latest = {"probityai": "0.1.0", "probity-ratchet": "0.2.1", "agent-evidence-vectors": "0.26.0"}
        self.assertEqual(CHECK.stale_pins(text, latest), ["probity-ratchet==0.1.2 (newest 0.2.1)"])
        self.assertEqual(CHECK.stale_pins("probityai==0.1.0", {"probityai": "0.1.0"}), [])

    def test_duplicate_component_identity_refuses(self):
        self.catalog["components"][1]["id"] = self.catalog["components"][0]["id"]
        with self.assertRaises(ValueError):
            CHECK.validate_profile(self.text, self.catalog)

    def test_malformed_reviewed_catalog_refuses(self):
        for catalog in (None, [], {}, {"components": []}, {"components": {}},
                        {"components": [None]}, {"components": [{"id": "x"}]}):
            with self.subTest(catalog=catalog), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text, catalog)

    def test_empty_or_nontext_component_fields_refuse(self):
        for field in ("id", "task", "display_name", "docs_url"):
            for value in ("", " ", None, True, 1, []):
                item = {**self.catalog["components"][0], field: value}
                catalog = {"components": [item, *self.catalog["components"][1:]]}
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    CHECK.validate_profile(self.text, catalog)

    def test_missing_duplicate_and_extra_tasks_refuse(self):
        for text in (self.text.replace(self.rows[0], ""),
                     self.text.replace(self.rows[0], self.rows[1]), self.text + "\n" + self.rows[0]):
            with self.subTest(text=text), self.assertRaises(ValueError):
                CHECK.validate_profile(text, self.catalog)

    def test_changed_task_identity_or_source_refuses(self):
        for old, new in (("Task 0", "Other task"), ("Tool 0", "Other tool"), ("a" * 40, "b" * 40)):
            with self.subTest(field=old), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text.replace(old, new, 1), self.catalog)

    def test_discovery_surface_required(self):
        for name in ("start.html", "start.md", "llms.txt", "lab.html"):
            with self.subTest(surface=name), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text.replace(name, "missing"), self.catalog)

    def test_supported_install_required(self):
        for install in ("", "```bash\nuvx other-package\n```",
                        "```bash\nuvx agent-evidence-vectors==latest\n```",
                        "```bash\npip install agent-evidence-vectors\n```"):
            with self.subTest(install=install), self.assertRaisesRegex(
                ValueError, "^The first code block must start with a versionless install of probityai or agent-evidence-vectors$"
            ):
                CHECK.validate_profile(self.text.replace(self.install, install), self.catalog)

    def test_badge_host_is_allowed(self):
        badge = "[![v](https://img.shields.io/pypi/v/agent-evidence-vectors.svg)](https://github.com/probityai/x)"
        self.assertEqual(len(CHECK.validate_profile(self.text + "\n" + badge, self.catalog)), 14)

    def test_badge_outer_link_is_checked(self):
        badge = "[![v](https://img.shields.io/pypi/v/x.svg)](https://example.com/elsewhere)"
        with self.assertRaises(ValueError):
            CHECK.validate_profile(self.text + "\n" + badge, self.catalog)

    def test_nonpublic_or_authenticated_links_refuse(self):
        for url in ("http://github.com/probityai", "https://example.com/private", "file:///tmp/data",
                    "https://user@github.com/probityai", "https://github.com.evil.example/path"):
            with self.subTest(url=url), self.assertRaises(ValueError):
                CHECK.validate_profile(self.text + f"\n[extra]({url})", self.catalog)

    def test_only_exact_source_urls_map_to_raw_bytes(self):
        source = self.catalog["components"][0]["docs_url"]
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
