import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from robot_evidence import HEADER, verify

SOURCE = Path(__file__).resolve().parents[1]


class PositionEvidenceTests(unittest.TestCase):
    def test_cli_pass_and_reject_bad_outcome(self):
        with tempfile.TemporaryDirectory() as d:
            file = Path(d) / 'trace.csv'
            header = ','.join(HEADER) + '\n'
            good = header + '0,odom,0,0,0,0,0,0\n100,odom,1,0,0,1,0,0\n200,odom,2,0,0,2,0.3,0.4\n'
            file.write_text(good)
            cmd = [sys.executable, str(SOURCE/'harness.py'), 'robot-evidence', str(file), '--frame', 'odom',
                   '--max-gap-ns', '100', '--max-rmse-m', '0.3', '--max-error-m', '0.5',
                   '--min-samples', '3', '--min-span-ns', '200']
            def run():
                p = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
                return p.returncode, json.loads(p.stdout)
            code, result = run()
            self.assertEqual(code, 0)
            self.assertAlmostEqual(result['rmse_m'], 0.5/math.sqrt(3))
            self.assertEqual(result['input_sha256'], hashlib.sha256(good.encode()).hexdigest())
            file.write_text(good.replace('200,odom', '201,odom').replace('2,0.3,0.4', '2,3,4'))
            code, result = run()
            self.assertEqual(code, 1)
            self.assertEqual(set(result['failures']), {'sample-gap','rmse','max-error'})
            self.assertEqual(result['max_error_m'], 5)
            file.write_text(header + '0,odom,0,0,0,0,0,0\n')
            self.assertEqual(run()[1]['failures'], ['insufficient-coverage'])

    def test_frame_clock_and_finite_coordinates(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'trace.csv'
            for line in ('2,map,0,0,0,0,0,0', '1,odom,0,0,0,0,0,0', '2,odom,0,0,0,nan,0,0'):
                path.write_text(','.join(HEADER) + '\n1,odom,0,0,0,0,0,0\n' + line + '\n')
                with self.assertRaises(ValueError):
                    verify(path, 'odom', 100, .3, .5)
            link = path.with_name('link')
            link.symlink_to(path)
            with self.assertRaises(OSError):
                verify(link, 'odom', 100, .3, .5)
