"""P205-R2 source and guarded deployment binding tests (no service mutation)."""
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "deployment/digitalocean/pass205_state/install.sh"
POST_COMPILE = ROOT / "bin/post_compile"


class Pass205StateBinding(unittest.TestCase):
    def test_installer_and_hook_parse_as_shell(self):
        for file in (INSTALLER, POST_COMPILE):
            with self.subTest(file=file):
                subprocess.run(["bash", "-n", str(file)], check=True)

    def test_installer_retains_service_owned_state_boundary(self):
        source = INSTALLER.read_text(encoding="utf-8")
        self.assertIn('STATE_ROOT=${HHS_PASS205_STATE_ROOT:-/var/lib/hhs/pass205}', source)
        self.assertIn('DATABASE_PATH=${HHS_PASS205_DB:-$STATE_ROOT/continuation.sqlite3}', source)
        self.assertIn('install -d -m 0750 -o "$service_user" -g "$service_group" "$STATE_ROOT"', source)
        self.assertIn('Environment=HHS_PASS205_DB=$DATABASE_PATH', source)
        self.assertIn('ReadWritePaths=$STATE_ROOT', source)
        self.assertIn("systemctl daemon-reload", source)
        self.assertIn('[[ $EUID -eq 0 ]]', source)

    def test_hook_never_invokes_installer_without_root_and_path(self):
        source = POST_COMPILE.read_text(encoding="utf-8")
        self.assertIn('[[ $EUID -eq 0 && -f deployment/digitalocean/pass205_state/install.sh ]]', source)
        self.assertIn('bash deployment/digitalocean/pass205_state/install.sh', source)
        self.assertIn('Skipping system Pass 205 state installation outside a root deployment context.', source)

    def test_build_reaches_language_check_without_host_provisioning(self):
        # Run the actual hook with inert commands and a simulated root context.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            hook = root / "bin/post_compile"
            hook.parent.mkdir()
            installer = root / INSTALLER.relative_to(ROOT)
            installer.parent.mkdir(parents=True)
            installer.write_text("echo provisioned; exit 17\n")
            lib = root / "hhs_runtime/builds/libhhs_runtime.so"
            lib.parent.mkdir(parents=True)
            lib.write_bytes(b"fixture")
            for name in ("make", "systemctl", "language"):
                tool = root / name
                tool.write_text("#!/bin/sh\necho " + name + ' "$@"\n')
                tool.chmod(0o755)
            pid = root / "pid1"
            manager = root / "manager"
            manager.mkdir()
            source = POST_COMPILE.read_text().replace("$EUID", "0")
            hook.write_text(source.replace("/proc/1/comm", str(pid))
                            .replace("/run/systemd/system", str(manager)))
            for authorized, process in (("0", "systemd"), ("1", "init"), ("1", "systemd")):
                pid.write_text(process + "\n")
                result = subprocess.run(["bash", str(hook)], capture_output=True, text=True,
                    env={"PATH": f"{root}:/usr/bin:/bin", "HHS_POST_COMPILE_PYTHON": "language",
                         "HHS_PASS205_DEPLOY_AUTHORIZED": authorized})
                if authorized == "1" and process == "systemd":
                    self.assertEqual(result.returncode, 17)
                    self.assertIn("provisioned", result.stdout)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("--require-assistant", result.stdout)
                    self.assertNotIn("provisioned", result.stdout)

    def test_installation_not_performed_by_unit_tests(self):
        self.assertTrue(INSTALLER.is_file())
        self.assertNotIn("systemctl daemon-reload", POST_COMPILE.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
