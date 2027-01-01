import csv,sys
from pathlib import Path
from decimal import Decimal
from common import BASE
folder=Path(sys.argv[1]) if len(sys.argv)>1 else BASE/"demo"
def table(name):
    with (folder/(name+".csv")).open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
rows=table("transactions")
agg=table("merchant")
assert len(rows)==len(set(r["id"] for r in rows))==19963
assert sum(int(r["fraud"]) for r in rows)==27
assert sum(bool(r["error"]) for r in rows)==574
ok=[r for r in rows if int(r["success"])]
assert len(ok)==19362
assert all((r["vnd"]!="")== (r["fraud"]=="0" and not r["error"]) for r in rows)
assert sum(Decimal(r["usd"]) for r in ok)==Decimal("1561554.06")
total=sum(int(r["vnd"]) for r in ok)
for length in (4,7,10):
    part=[r for r in agg if len(r["period"])==length]
    assert sum(int(r["qty"]) for r in part)==len(ok)
    assert sum(int(r["vnd"]) for r in part)==total
print("PASS",len(rows),len(ok),total)
