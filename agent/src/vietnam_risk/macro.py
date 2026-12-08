"""Fixed-source annual macro context; no arbitrary URL fetch / live quotes."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from urllib.request import Request, build_opener, HTTPRedirectHandler
from concurrent.futures import ThreadPoolExecutor
from .analysis import number

INDICATORS = {
    "NY.GDP.MKTP.KD.ZG":("Tăng trưởng GDP","%"),
    "FP.CPI.TOTL.ZG":("Lạm phát CPI","%"),
    "PA.NUS.FCRF":("Tỷ giá chính thức bình quân năm","VND/USD"),
    "FS.AST.PRVT.GD.ZS":("Tín dụng nội địa khu vực tư nhân / GDP","%"),
}
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

def fetch_macro():
    def load(item):
        code,(label,unit)=item
        url=f"https://api.worldbank.org/v2/country/VNM/indicator/{code}?format=json&per_page=15"
        result={"code":code,"label":label,"unit":unit,"source_url":url,"frequency":"annual","observations":[]}
        try:
            with build_opener(NoRedirect()).open(Request(url,headers={"Accept":"application/json","User-Agent":"VibeTrading-VietnamResearch/1.0"}), timeout=8) as response:
                raw=response.read(500_001)
            if len(raw)>500_000: raise ValueError("Response too large")
            metadata, rows=json.loads(raw)
            if not isinstance(rows,list): raise ValueError("Invalid observation list")
            for r in rows:
                if r.get("countryiso3code")!="VNM" or r.get("indicator",{}).get("id")!=code:
                    raise ValueError("Unexpected source identity")
                year=r.get("date")
                if not isinstance(year,str) or len(year)!=4 or not year.isdigit(): raise ValueError("Invalid year")
                if r.get("value") is not None:
                    result["observations"].append({"year":year,"value":str(number(r["value"],code))})
            result["observations"].sort(key=lambda r:r["year"],reverse=True)
            result["source_updated"]=metadata.get("lastupdated")
            result["status"]="ok" if result["observations"] else "unavailable"
        except Exception:
            result.update(status="unavailable",observations=[],error="Không lấy được dữ liệu nguồn hoặc dữ liệu trả về không hợp lệ.")
        return result
    with ThreadPoolExecutor(max_workers=4) as pool:
        series=list(pool.map(load,INDICATORS.items()))
    return {"source":"World Bank WDI","retrieved_at":datetime.now(timezone.utc).isoformat(),"series":series,
            "note":"Số liệu hàng năm, có độ trễ; không thay thế tỷ giá trung tâm hoặc lãi suất liên ngân hàng hằng ngày của NHNN."}
