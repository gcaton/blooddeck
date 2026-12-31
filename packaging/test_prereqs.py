"""Exercise setup without installing software or changing device permissions."""

import contextlib
import io
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import call, patch
import zipfile

import prereqs

host_packages = prereqs.missing_packages


class PrereqsTests(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.folder = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.rules = self.folder / "60-blooddeck.rules"
        self.output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        stack.enter_context(patch.object(prereqs, "SYSTEM_RULES", self.rules))
        stack.enter_context(patch.object(prereqs, "PREFIX", self.folder))
        self.run = stack.enter_context(patch.object(prereqs, "run"))
        self.admin = stack.enter_context(patch.object(prereqs, "admin"))
        self.packages = stack.enter_context(patch.object(prereqs, "missing_packages", return_value={}))

    def test_missing_extension_is_reported_then_installed_only_once_for_the_user(self):
        manifest = {"runtime": "Platform", "sdk": "Sdk", "runtime-version": "25.08",
                    "sdk-extensions": ["Sdk.Extension.llvm20"]}
        installed = {"Platform//25.08", "Sdk//25.08"}
        llvm = "Sdk.Extension.llvm20//25.08"

        def info(*command):
            self.assertEqual(command[:-1], ("flatpak", "info", "--show-ref"))
            return command[-1] in installed

        def install(*command):
            if command[:2] == ("flatpak", "install"):
                installed.update(command[4:])

        self.run.side_effect = install
        with patch("shutil.which", return_value="flatpak-builder"), \
             patch("subprocess.check_output", return_value=json.dumps(manifest)), \
             patch.object(prereqs, "succeeds", side_effect=info):
            with self.assertRaisesRegex(SystemExit, "just prereqs"):
                prereqs.main(["--check"])
            self.assertIn(llvm, self.output.getvalue())
            self.run.assert_not_called()
            prereqs.main([])
            prereqs.main([])
        self.assertEqual(self.run.call_count, 2)
        self.assertEqual(self.run.call_args, call("flatpak", "install", "--user", "flathub", llvm))
        self.admin.assert_not_called()

    def test_packages_are_grouped_and_checked_again_after_install(self):
        self.packages.return_value = {"xcb": ("libxcb-devel", "libxcb1-dev"),
                                      "xcb-randr": ("libxcb-devel", "libxcb-randr0-dev")}
        with patch("shutil.which", side_effect=lambda name: name == "dnf"):
            with self.assertRaisesRegex(SystemExit, "Still missing"):
                prereqs.main([])
        self.admin.assert_called_once_with("dnf", "install", "libxcb-devel")
        with patch("shutil.which", side_effect=lambda name: name == "apt-get"):
            prereqs.install_packages(self.packages.return_value)
        self.assertEqual(self.admin.call_args, call("apt-get", "install", "libxcb-randr0-dev", "libxcb1-dev"))

    def test_plugin_tools_are_checked_on_the_host_only_when_selected(self):
        self.packages.side_effect = host_packages
        with patch("shutil.which", side_effect=lambda name: None if name in ("wpctl", "pw-record") else name), \
             patch.object(prereqs, "missing_refs", return_value=[]), \
             patch.object(prereqs, "succeeds", return_value=False) as probe:
            prereqs.main(["--check"])
            probe.assert_not_called()
            with self.assertRaisesRegex(SystemExit, "just prereqs --plugins"):
                prereqs.main(["--plugins", "--check"])
            self.assertIn("wpctl", self.output.getvalue())
            self.assertIn("pw-record", self.output.getvalue())
            self.assertIn("websocket-client", self.output.getvalue())
            self.assertEqual(probe.call_args.args[:3], ("python3", "-I", "-c"))
        self.admin.assert_not_called()

    def test_wallpaper_tools_follow_the_desktop(self):
        args = SimpleNamespace(native=False, flatpak=False, udev=False, plugins=True)
        for desktop, wanted in [("KDE", "plasma-apply-wallpaperimage"), ("X-Cinnamon", "gsettings"), ("ubuntu:GNOME", "gsettings")]:
            with self.subTest(desktop=desktop), patch.dict(os.environ, XDG_CURRENT_DESKTOP=desktop), \
                 patch("shutil.which", return_value=None), patch.object(prereqs, "succeeds", return_value=True):
                missing = host_packages(args)
                self.assertIn("curl", missing)
                self.assertEqual(missing["pw-record"], ("pipewire-utils", "pipewire-bin"))
                self.assertEqual(missing.keys() & {"gsettings", "plasma-apply-wallpaperimage"}, {wanted})
                self.assertEqual("kscreen-doctor" in missing, desktop == "KDE")

    def test_explicit_blood_path_is_never_overwritten(self):
        compiler = self.folder / "blood"
        compiler.write_text("custom")
        with patch.dict(os.environ, BLOOD=str(compiler)), patch.object(prereqs, "BLOOD", str(compiler)):
            with self.assertRaisesRegex(SystemExit, "Set BLOOD"):
                prereqs.install_blood()
        self.assertEqual(compiler.read_text(), "custom")

    def test_native_checks_offline_but_can_populate_a_new_cache(self):
        with patch.object(prereqs, "has_blood", return_value=True), \
             patch.object(prereqs, "has_wgpu", return_value=True), \
             patch.object(prereqs, "succeeds", side_effect=[False, False, True]) as probe:
            with self.assertRaisesRegex(SystemExit, "just prereqs native"):
                prereqs.main(["native", "--check"])
            self.run.assert_not_called()
            prereqs.main(["native"])
        self.run.assert_called_once_with(prereqs.BLOOD, "pkg", "fetch")
        self.assertEqual(probe.call_args_list, [call(prereqs.BLOOD, "--frozen", "pkg", "fetch", "--offline")] * 3)

    def test_bad_archive_is_rejected_before_install(self):
        with patch.dict(os.environ, XDG_CACHE_HOME=str(self.folder)), \
             patch("urllib.request.urlopen", return_value=io.BytesIO(b"bad download")):
            with self.assertRaisesRegex(SystemExit, "SHA-256 mismatch"):
                prereqs.install_wgpu()
        self.admin.assert_not_called()

    def test_existing_header_is_preserved_without_a_partial_install(self):
        archive = self.folder / "test.zip"
        with zipfile.ZipFile(archive, "w") as bundle:
            for name in prereqs.WGPU:
                bundle.writestr(name, "new")
        header = self.folder / "include/webgpu/wgpu.h"
        header.parent.mkdir(parents=True)
        header.write_text("custom")
        with patch.object(prereqs, "archive", return_value=archive):
            with self.assertRaisesRegex(SystemExit, "Refusing to replace"):
                prereqs.install_wgpu()
        self.assertEqual(header.read_text(), "custom")
        self.admin.assert_not_called()

    def test_rules_are_opt_in_never_retrigger_devices_and_preserve_local_edits(self):
        def install(*command):
            if command[0] == "install":
                shutil.copyfile(command[2], command[3])

        self.admin.side_effect = install
        with patch.object(prereqs, "missing_refs", return_value=[]):
            prereqs.main([])
            with self.assertRaisesRegex(SystemExit, "--udev"):
                prereqs.main(["--check", "--udev"])
            self.admin.assert_not_called()
            prereqs.main(["--udev"])
            prereqs.main(["--udev"])
            self.rules.write_text("custom")
            with self.assertRaisesRegex(SystemExit, "merge changes"):
                prereqs.main(["--udev"])
        self.assertEqual(self.rules.read_text(), "custom")
        self.assertEqual(self.admin.call_args_list, [
            call("install", "-Dm644", prereqs.RULES, self.rules),
            call("udevadm", "control", "--reload"),
        ])


if __name__ == "__main__":
    unittest.main()
