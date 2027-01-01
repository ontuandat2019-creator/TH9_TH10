import csv, io, os
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from collections import defaultdict

BASE = Path(__file__).resolve().parent
FIELDS = "id user_id card tx_date tx_time merchant city state usd error fraud success rate rate_day source vnd hour weekend".split()

def events():
    with (BASE / "data.csv").open(encoding="utf-8-sig", newline="") as f:
        for i, r in enumerate(csv.DictReader(f), 1):
            dt = datetime.strptime(" ".join(r[k] for k in ("Year","Month","Day","Time")), "%Y %m %d %H:%M")
            assert r["Is Fraud?"] in ("Yes","No"), i
            yield dict(id=i, user_id=r["User"], card=r["Card"], stamp=dt.isoformat(" "),
                       merchant=r["Merchant Name"], city=r["Merchant City"], state=r["Merchant State"],
                       usd=str(Decimal(r["Amount"].removeprefix("$"))), error=r["Errors?"].strip(),
                       fraud=int(r["Is Fraud?"]=="Yes"))

def convert(r, fx):
    dt = datetime.fromisoformat(r.pop("stamp"))
    ok = not r["fraud"] and not r["error"]
    rate, day, source = fx if ok else ("","","")
    return dict(r, tx_date=dt.strftime("%d/%m/%Y"), tx_time=dt.strftime("%H:%M:%S"),
                hour=dt.hour, weekend=int(dt.weekday()>=5), success=int(ok), rate=rate,
                rate_day=day, source=source,
                vnd=int((Decimal(r["usd"])*Decimal(rate)).quantize(Decimal("1"),rounding=ROUND_HALF_UP)) if ok else "")

def encode(rows, fields=FIELDS):
    s=io.StringIO(newline="")
    w=csv.DictWriter(s,fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
    return s.getvalue().encode("utf-8")

def publish(rows, folder):
    folder=Path(folder)
    folder.mkdir(exist_ok=True,parents=True)
    def save(name,data):
        tmp=folder/(name+".tmp")
        tmp.write_bytes(data)
        os.replace(tmp,folder/name)
    totals=defaultdict(lambda:[0,0])
    for r in rows:
        if int(r["success"]):
            d,m,y=r["tx_date"].split("/")
            for key in (y,y+"-"+m,y+"-"+m+"-"+d):
                a=totals[key,r["merchant"]]
                a[0]+=1
                a[1]+=int(r["vnd"])
    result=[dict(period=k,merchant=m,qty=v[0],vnd=v[1]) for (k,m),v in sorted(totals.items())]
    save("merchant.csv", encode(result,["period","merchant","qty","vnd"]))
    save("transactions.csv",encode(rows))
    print("rows",len(rows),"success",sum(int(r["success"]) for r in rows),"fraud",sum(int(r["fraud"]) for r in rows))

if __name__=="__main__":
    import sys
    rate=Decimal(sys.argv[1] if len(sys.argv)>1 else "25000")
    rows=[convert(r,(rate,"DEMO","DEMO")) for r in events()]
    publish(rows, BASE/"demo")
