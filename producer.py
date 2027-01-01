import argparse, random, time, json
from kafka import KafkaProducer
from common import events

p=argparse.ArgumentParser()
p.add_argument("--start",type=int,default=1)
p.add_argument("--limit",type=int)
p.add_argument("--fast",action="store_true",help="Chỉ dùng để kiểm tra nhanh")
args=p.parse_args()
producer=KafkaProducer(bootstrap_servers="kafka:9092",acks="all",
                       value_serializer=lambda x: json.dumps(x).encode())
try:
    sent=0
    for r in events():
        if r["id"]<args.start:
            continue
        if args.limit is not None and sent>=args.limit:
            break
        if sent and not args.fast:
            time.sleep(random.uniform(1,5))
        m=producer.send("pos",value=r,key=str(r["id"]).encode()).get(timeout=30)
        sent+=1
        if not args.fast or sent%500==0:
            print("id",r["id"],"offset",m.offset)
    print("sent",sent)
finally:
    producer.close()
