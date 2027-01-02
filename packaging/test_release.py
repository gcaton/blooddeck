"""Plan releases in a throwaway repository."""

import contextlib
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

import release

TOP = Path(__file__).parents[1]
TODAY = "2030-01-02"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.top = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        for name in (release.PACKAGE, release.ABOUT, release.METAINFO):
            (self.top / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(TOP / name, self.top / name)
        self.git("init", "--quiet", "--initial-branch=main")
        self.git("add", ".")
        self.commit("feat: begin")

    def git(self, *args):
        subprocess.run(["git", "-C", self.top, "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                       check=True, capture_output=True)

    def commit(self, message):
        self.git("commit", "--quiet", "--allow-empty", "--message", message)

    def plan(self, wanted=""):
        return release.prepare(self.top, wanted, TODAY)

    def publish(self, wanted=""):
        """Tag a release commit beside main, as the workflow does."""
        version, previous = self.plan(wanted)
        self.git("checkout", "--quiet", "--detach")
        self.git("commit", "--quiet", "--all", "--allow-empty", "--message", f"chore: release v{version}")
        self.git("tag", f"v{version}")
        self.git("checkout", "--quiet", "main")
        return version, previous

    def releases(self):
        return ET.parse(self.top / release.METAINFO).findall("releases/release")

    def test_first_release_uses_the_version_in_the_package(self):
        self.assertEqual(self.plan(), ("0.1.0", ""))
        entry, = self.releases()
        self.assertEqual(entry.get("date"), TODAY)
        self.assertIn("Create profiles", entry.findtext("description/p"))

    def test_the_biggest_change_decides(self):
        self.publish()
        for message, expected in (
            ("fix: a", "0.1.1"),
            ("docs: b", "0.1.1"),
            ("feat(deck): c", "0.2.0"),
            ("fix!: d", "0.2.0"),
        ):
            self.commit(message)
            with self.subTest(message):
                self.assertEqual(self.plan(), (expected, "v0.1.0"))
                self.git("checkout", "--", ".")

    def test_breaking_changes_after_one(self):
        self.publish("1.0.0")
        for message in ("fix!: a", "fix: a\n\nBREAKING CHANGE: b", "fix: a (#3)\n\n* feat!: b"):
            with self.subTest(message):
                self.assertEqual(release.next_version((1, 0, 0), [message]), (2, 0, 0))

    def test_a_subject_without_a_known_type_is_a_patch(self):
        self.assertEqual(release.next_version((0, 1, 0), ["Update the icon"]), (0, 1, 1))

    def test_nothing_to_release(self):
        self.publish()
        with self.assertRaisesRegex(SystemExit, "Nothing to release"):
            self.plan()
        self.commit("docs: a\n\n* feat: mentioned in the body")
        self.commit("ci: b")
        with self.assertRaisesRegex(SystemExit, "Nothing to release"):
            self.plan()

    def test_a_chosen_version(self):
        self.publish()
        self.commit("docs: a")
        for wrong in ("0.1.0", "0.0.9", "v0.2.0", "1.0", "01.0.0", "1.0.0\nx"):
            with self.subTest(wrong), self.assertRaises(SystemExit):
                self.plan(wrong)
        self.assertEqual(self.plan("1.0.0"), ("1.0.0", "v0.1.0"))

    def test_tags_are_compared_as_numbers(self):
        self.publish("0.9.0")
        self.commit("feat: a")
        self.assertEqual(self.publish(), ("0.10.0", "v0.9.0"))
        self.git("tag", "v1.0.0-beta")
        self.commit("fix: b")
        self.assertEqual(self.plan(), ("0.10.1", "v0.10.0"))

    def test_every_file_gets_the_version(self):
        self.publish()
        self.commit("feat: a")
        self.plan()
        self.assertIn('version: "0.2.0"', (self.top / release.PACKAGE).read_text())
        self.assertIn('VERSION: str = "0.2.0"', (self.top / release.ABOUT).read_text())
        text = (self.top / release.METAINFO).read_text()
        self.assertEqual(text.count("/blooddeck/v0.2.0/packaging/"), 3)
        self.assertNotIn("/v0.1.0/", text)

    def test_notes_list_changes_and_keep_earlier_releases(self):
        self.publish()
        self.commit("fix: one")
        self.publish()
        self.commit("feat(deck): add <b> & more (#12)")
        self.commit("docs: hidden")
        self.publish()
        self.git("checkout", "--quiet", "v0.2.0")
        entries = self.releases()
        self.assertEqual([e.get("version") for e in entries], ["0.2.0", "0.1.1", "0.1.0"])
        self.assertEqual([li.text for li in entries[0].iter("li")], ["Add <b> & more"])
        self.assertEqual([li.text for li in entries[1].iter("li")], ["One"])

    def test_output_is_for_the_workflow(self):
        with contextlib.redirect_stdout(io.StringIO()) as out:
            release.main([], self.top)
        self.assertEqual(out.getvalue(), "tag=v0.1.0\nprevious=\n")


if __name__ == "__main__":
    unittest.main()
