"""The in-memory fake ADB must always shut down, whatever its thread is doing."""
import os
import tempfile
import threading
import time
import unittest

from tests._fast import FakeAdbServer


class FakeAdbServerTest(unittest.TestCase):
    def test_exit_returns_when_the_thread_already_ended(self):
        # The script's last adb call is answered, the thread sees _stop and leaves before
        # __exit__ gets to wake it: nobody reads the pipe any more.
        with tempfile.TemporaryDirectory() as tmp:
            server = FakeAdbServer(tmp, lambda args: (0, "", ""))
            server.__enter__()
            server._stop = True
            with open(server.req, "wb"):
                pass
            server._thread.join(timeout=5)
            self.assertFalse(server._thread.is_alive())
            leaving = threading.Thread(target=server.__exit__, args=(None, None, None), daemon=True)
            leaving.start()
            leaving.join(timeout=3)
            stuck = leaving.is_alive()
            if stuck:  # let it go, so a failure does not hang the run
                os.close(os.open(server.req, os.O_RDONLY | os.O_NONBLOCK))
            self.assertFalse(stuck, "__exit__ waits for a reader that is gone")

    def test_exit_wakes_an_idle_thread(self):
        with tempfile.TemporaryDirectory() as tmp:
            began = time.monotonic()
            with FakeAdbServer(tmp, lambda args: (0, "", "")) as _:
                pass
            self.assertLess(time.monotonic() - began, 1.5)


if __name__ == "__main__":
    unittest.main()
