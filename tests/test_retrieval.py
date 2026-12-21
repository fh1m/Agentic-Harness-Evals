"""A known-answer case with many planned checks and three observations."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evidence import select


class RetrievalTests(unittest.TestCase):
    def test_find_three_observations_among_eighteen_plans(self):
        events = ("quota", "resume", "diagnostics")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for event in events:
                (root/f"{event}.md").write_text(
                    f"# Incident\nObserved {event}: real fixture condition at revision K.\n")
                for i in range(6):
                    (root/f"{event}-plan-{i}.md").write_text(
                        f"# Planned {event} checks {i}\n{event} {event} checklist.\n"
                        "Observed setup for a different event.\n")
            names = sorted(p.name for p in root.iterdir())
            self.assertEqual(len(names), 21)
            for event in events:
                result = select(root, names, ["observed", event], context=0)
                self.assertEqual(result["total"], 1)
                match, = result["matches"]
                self.assertEqual((match["path"], match["line"]), (event + ".md", 2))
                self.assertEqual(match["sha256"], sha256((root/match["path"]).read_bytes()).hexdigest())

    def test_does_not_join_words_across_lines(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root/"notes").write_text("Expected drift.\nObserved noise.\n")
            self.assertEqual(select(root, ["notes"], ["drift", "observed"])["total"], 0)
