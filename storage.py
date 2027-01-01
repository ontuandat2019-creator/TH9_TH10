import requests
ROOT="http://hdfs:9870/webhdfs/v1/lab/"
def call(method,path,op,**params):
    res=requests.request(method,ROOT+path,params={"op":op,"user.name":"hadoop",**params},
                         timeout=45,allow_redirects=False)
    res.raise_for_status()
    return res

def read(path):
    r=call("GET",path,"OPEN")
    data=requests.get(r.headers["Location"],timeout=60)
    data.raise_for_status()
    return data.content

def files(folder):
    return sorted(x["pathSuffix"] for x in call("GET",folder,"LISTSTATUS").json()["FileStatuses"]["FileStatus"]
                  if x["pathSuffix"].endswith(".csv"))

def put(path,content):
    tmp=path+".partial"
    res=call("PUT",tmp,"CREATE",overwrite="true")
    upload=requests.put(res.headers["Location"],data=content,timeout=60)
    upload.raise_for_status()
    if not call("PUT",tmp,"RENAME",destination="/lab/"+path).json()["boolean"]:
        if read(path)!=content:
            raise RuntimeError(path)
        call("DELETE",tmp,"DELETE")
