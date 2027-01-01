import csv, sys, statistics
from collections import Counter, defaultdict, deque
from datetime import datetime
from decimal import Decimal
from common import BASE

def report(rows):
    ok=[r for r in rows if int(r["success"])]
    bad=[r for r in rows if int(r["fraud"])]
    def count(rs,k):
        return Counter(r[k] for r in rs)
    def sums(k):
        c=Counter()
        for r in ok:
            c[r[k]]+=Decimal(r["usd"])
        return c.most_common(3)
    print("All / valid / fraud / errors / negative",len(rows),len(ok),len(bad),sum(bool(r["error"]) for r in rows),sum(Decimal(r["usd"])<0 for r in rows))
    print("Net USD",sum(Decimal(r["usd"]) for r in ok),"VND",sum(int(r["vnd"]) for r in ok))
    h=count(ok,"hour")
    hourly=[h[str(i)] for i in range(24)]
    limit=statistics.mean(hourly)+2*statistics.pstdev(hourly)
    print("1. Peaks",h.most_common(3),"threshold",round(limit,2),"above",[i for i,n in enumerate(hourly) if n>limit])
    print("2. City USD",sums("city"))
    print("3. Merchant count",count(ok,"merchant").most_common(3),"USD",sums("merchant"))
    for k in ["city","merchant"]:
        total,flags=count(rows,k),count(bad,k)
        print("4.",k,"rate %, group, fraud, n",sorted([(round(100*f/total[g],3),g,f,total[g]) for g,f in flags.items() if total[g]>=30 and f/total[g]>2*len(bad)/len(rows)],reverse=True)[:5])
    queues=defaultdict(deque)
    peaks={}
    timed=[(datetime.strptime(r["tx_date"]+" "+r["tx_time"],"%d/%m/%Y %H:%M:%S"),r["user_id"]) for r in rows]
    for t,u in sorted(timed):
        q=queues[u]
        q.append(t)
        while (t-q[0]).total_seconds()>300:
            q.popleft()
        if len(q)>peaks.get(u,(0,))[0]:
            peaks[u]=(len(q),str(q[0]),str(t))
    print("5. Peak attempts in 5 min",peaks)
    large=[r for r in ok if Decimal(r["usd"])>=200]
    print("6. >=200 USD",len(large),count(large,"hour").most_common(3),count(large,"city").most_common(3))
    for k in ["hour","city","merchant"]:
        print("7.",k,count(bad,k).most_common(4))
    for w in "01":
        part=[r for r in ok if r["weekend"]==w]
        n=len(count(part,"tx_date"))
        if n:
            print("8. weekend",w,len(part),"active days",n,"per active day",round(len(part)/n,3),"mean USD",round(sum(Decimal(r["usd"]) for r in part)/len(part),2))
    print("9. users",count(rows,"user_id"),"errors",count([r for r in rows if r["error"]],"user_id"),"fraud",count(bad,"user_id"))
if __name__=="__main__":
    with open(sys.argv[1] if len(sys.argv)>1 else BASE/"demo/transactions.csv",encoding="utf-8-sig",newline="") as f:
        report(list(csv.DictReader(f)))
