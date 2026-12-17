import unittest

from sampheas_ai.cpu_progress import TokenProgress


class Tokens(list):
    def reshape(self, _):
        return self

    def tolist(self):
        return list(self)


class CpuProgressTests(unittest.TestCase):
    def test_resume_keeps_generated_tokens_without_repeating_prompt(self):
        checkpoints = []
        progress = TokenProgress({}, lambda key, record: checkpoints.append(record))
        stream = progress.for_prompt([98, 99], 16)
        stream.put(Tokens([98, 99]))
        stream.put(Tokens([3]))
        self.assertEqual(checkpoints, [{"tokens": [3], "finished": False}])

        resumed = progress.for_prompt([98, 99], 16)
        resumed.put(Tokens([98, 99, 3]))
        resumed.put(Tokens([4]))
        resumed.end()

        saved = progress.for_prompt([98, 99], 16)
        self.assertEqual(saved.tokens, [3, 4])
        self.assertTrue(saved.finished)
        self.assertFalse(progress.for_prompt([98, 99], 20).finished)
