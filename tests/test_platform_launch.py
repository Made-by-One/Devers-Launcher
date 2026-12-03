import unittest
from devers.platform_launch import launch_command


class LaunchTests(unittest.TestCase):
    def test_windows_script(self):
        self.assertEqual(launch_command("game.bat", "win32")[:2], ["cmd", "/c"])

    def test_linux_wine(self):
        self.assertEqual(launch_command("game.exe", "linux", lambda _: "wine")[0], "wine")
        with self.assertRaises(OSError):
            launch_command("game.exe", "linux", lambda _: None)

    def test_macos_app(self):
        self.assertEqual(launch_command("game.app", "darwin")[:3], ["open", "-W", "-a"])

    def test_shell_script(self):
        self.assertEqual(launch_command("game.sh", "linux")[0], "/bin/sh")
