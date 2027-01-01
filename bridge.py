import csv,io,time,threading,traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from storage import read,files,put
from common import publish,BASE
from analysis import report

lock=threading.Lock()
cache={}
def refresh():
    batches=files("events")
    if not batches:
        raise ValueError("Chưa có batch")
    rows={}
    for name in batches:
        if name not in cache:
            cache[name]=list(csv.DictReader(io.StringIO(read("events/"+name).decode("utf8"))))
        for row in cache[name]:
            rows.setdefault(int(row["id"]),row)
    data=[rows[i] for i in sorted(rows)]
    publish(data,BASE/"live")
    report(data)
    tag=str(time.time_ns())
    for table in ["merchant","transactions"]:
        put(table+"/"+tag+".csv",(BASE/"live"/(table+".csv")).read_bytes())
    return str(len(data)).encode()

class Handler(BaseHTTPRequestHandler):
    def serve(self,post):
        try:
            with lock:
                if post and self.path=="/refresh":
                    body=refresh()
                elif not post and self.path in ("/transactions.csv","/merchant.csv"):
                    folder=self.path[1:-4]
                    body=read(folder+"/"+files(folder)[-1])
                else:
                    self.send_error(404)
                    return
            self.send_response(200)
            self.send_header("Content-Type","text/plain" if post else "text/csv; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        except Exception as e:
            traceback.print_exc()
            self.send_error(503,type(e).__name__)
    def do_GET(self):
        self.serve(False)
    def do_POST(self):
        self.serve(True)

if __name__=="__main__":
    ThreadingHTTPServer(("0.0.0.0",8765),Handler).serve_forever()
