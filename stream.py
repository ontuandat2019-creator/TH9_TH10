from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType
from common import FIELDS, encode
from storage import put,call,read,files
import csv,io
from analysis import report
from fx import rate

spark=SparkSession.builder.appName("HD10-POS").config("spark.sql.session.timeZone","Asia/Ho_Chi_Minh").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
schema=StructType()
for k in "id user_id card stamp merchant city state usd error fraud".split():
    schema.add(k,"integer" if k in ("id","fraud") else "string")
source=(spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers","kafka:9092").option("subscribe","pos")
        .option("startingOffsets","earliest").option("maxOffsetsPerTrigger",1000).load())
events=(source.select(F.from_json(F.col("value").cast("string"),schema,{"mode":"FAILFAST"}).alias("p"))
        .select("p.*").withColumn("stamp",F.to_timestamp("stamp"))
        .withColumn("usd",F.col("usd").cast("decimal(16,2)"))
        .withColumn("success",((F.col("fraud")==0)&(F.col("error")=="")).cast("int"))
        .withColumn("tx_date",F.date_format("stamp","dd/MM/yyyy"))
        .withColumn("tx_time",F.date_format("stamp","HH:mm:ss"))
        .withColumn("hour",F.hour("stamp"))
        .withColumn("weekend",F.dayofweek("stamp").isin(1,7).cast("int")))

seen={}
def update(content):
    for row in csv.DictReader(io.StringIO(content.decode("utf8"))):
        seen.setdefault(int(row["id"]),row)

def process(batch,bid):
    if batch.isEmpty():
        return
    value,day,src=rate()
    ok=F.col("success")==1
    result=(batch.withColumn("rate",F.when(ok,F.lit(value)))
        .withColumn("rate_day",F.when(ok,F.lit(day)))
        .withColumn("source",F.when(ok,F.lit(src)))
        .withColumn("vnd",F.round(F.col("usd")*F.col("rate"),0).cast("long")))
    rows=[r.asDict() for r in result.select(*FIELDS).orderBy("id").collect()]
    if any(r["tx_date"] is None or r["usd"] is None or r["success"] is None for r in rows):
        raise ValueError("Invalid batch")
    content=encode(rows)
    put(f"events/{bid:012d}.csv",content)
    update(content)
    report(list(seen.values()))
    print("batch",bid,"n",len(rows),"ok",sum(r["success"] for r in rows),"fraud",sum(r["fraud"] for r in rows),"FX",value,src,flush=True)

call("PUT","events","MKDIRS")
for name in files("events"):
    update(read("events/"+name))
query=(events.writeStream.foreachBatch(process)
       .option("checkpointLocation","hdfs://hdfs:9000/lab/checkpoint")
       .trigger(processingTime="5 seconds").start())
query.awaitTermination()
