import os, requests
from decimal import Decimal
from datetime import datetime
from zoneinfo import ZoneInfo
from xml.etree import ElementTree as ET
from bs4 import BeautifulSoup

def vcb():
    res=requests.get("https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx?b=1",timeout=10)
    res.raise_for_status()
    return ET.fromstring(res.content).find(".//Exrate[@CurrencyCode='USD']").attrib["Transfer"].replace(",","")

def agribank():
    res=requests.get("https://www.agribank.com.vn/vn/ty-gia",timeout=12)
    res.raise_for_status()
    for tr in BeautifulSoup(res.content,"html.parser").select("tr"):
        cells=[td.get_text(strip=True) for td in tr.select("td")]
        if len(cells)>=4 and cells[0]=="USD":
            value=cells[2].replace(" ","")
            if "," in value and value.rfind(",")>value.rfind(".") and len(value.split(",")[-1])==2:
                return value.replace(".","").replace(",",".")
            if "." in value and len(value.split(".")[-1])==3 and "," not in value:
                return value.replace(".","")
            return value.replace(",","")
    raise ValueError("USD row missing")

_cache={}
def rate():
    today=datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
    if today not in _cache:
        sources=[("DEMO",lambda: os.environ["FX_DEMO"])] if os.getenv("FX_DEMO") else [("VCB",vcb),("Agribank",agribank)]
        for name,fetch in sources:
            try:
                value=Decimal(fetch())
                if not 10000 < value < 50000:
                    raise ValueError(value)
                _cache[today]=(value,today,name)
                break
            except Exception as e:
                print(name,e)
        else:
            raise RuntimeError("Không có tỷ giá hợp lệ. Kiểm tra nguồn rồi khởi động lại Spark.")
    return _cache[today]

if __name__=="__main__":
    print(rate())
