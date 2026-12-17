import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from sampheas_ai.web import runtime


class InterviewStatusTests(unittest.TestCase):
    def test_saved_checkpoint_alone_cannot_indicate_a_live_connection(self):
        with TemporaryDirectory() as folder, patch.dict(os.environ, {"SAMPHEAS_COLAB_QUEUE": folder}):
            Path(folder, "ready.json").write_text('{"device":"Colab Tesla T4"}')
            marker = Path(folder, "online")
            self.assertFalse(runtime()["colab_online"])
            marker.touch()
            self.assertTrue(runtime()["colab_online"])
            os.utime(marker, (1, 1))
            self.assertFalse(runtime()["colab_online"])
            marker.unlink()
            self.assertTrue(runtime()["remote_interview"])
            self.assertFalse(runtime()["colab_online"])
