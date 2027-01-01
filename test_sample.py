import csv
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import common

class SampleTest(unittest.TestCase):
    def test_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(common.BASE / "examples/transactions.sample.csv", root / "data.csv")
            with patch.object(common, "BASE", root):
                rows = [common.convert(e, ("25000","DEMO","DEMO")) for e in common.events()]
            self.assertEqual([r["vnd"] for r in rows], [250000, "", "", -62500, 5000000])
            self.assertEqual(rows[0]["tx_date"], "31/12/2024")
            self.assertEqual(rows[-1]["weekend"], 1)
            common.publish(rows, root)
            with (root / "merchant.csv").open(encoding="utf-8", newline="") as f:
                totals = list(csv.DictReader(f))
            for size in (4, 7, 10):
                group = [r for r in totals if len(r["period"]) == size]
                self.assertEqual(sum(int(r["qty"]) for r in group), 3)
                self.assertEqual(sum(int(r["vnd"]) for r in group), 5187500)

if __name__ == "__main__":
    unittest.main()
