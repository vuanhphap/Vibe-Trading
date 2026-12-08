"""Evidence-linked Vietnam financial screening, without broker or model access."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from decimal import Decimal, InvalidOperation, localcontext
from urllib.parse import urlsplit

VERSION = "vn-risk/v1"
MAX_INPUT = 200_000
MONEY = {
    "assets", "liabilities", "equity", "current_assets", "current_liabilities",
    "revenue", "profit", "operating_cashflow", "interest_expense", "ebit",
    "receivables", "inventory", "gross_loans", "npl", "loan_loss_reserves",
    "customer_deposits", "group2_loans", "related_party_loans",
}
SIGNED = {"equity", "profit", "operating_cashflow", "ebit"}
FLOW = {"revenue", "profit", "operating_cashflow", "interest_expense", "ebit"}
BANK = {"gross_loans", "npl", "loan_loss_reserves", "customer_deposits", "group2_loans", "related_party_loans"}
LABELS = {
    "assets":"Tổng tài sản", "liabilities":"Nợ phải trả", "equity":"Vốn chủ sở hữu",
    "current_assets":"Tài sản ngắn hạn", "current_liabilities":"Nợ ngắn hạn",
    "revenue":"Doanh thu", "profit":"Lợi nhuận sau thuế", "operating_cashflow":"Dòng tiền kinh doanh",
    "interest_expense":"Chi phí lãi vay", "ebit":"EBIT", "receivables":"Phải thu",
    "inventory":"Hàng tồn kho", "gross_loans":"Cho vay khách hàng (gộp)", "npl":"Nợ nhóm 3–5",
    "loan_loss_reserves":"Dự phòng cho vay khách hàng", "customer_deposits":"Tiền gửi khách hàng",
    "group2_loans":"Nợ nhóm 2", "related_party_loans":"Cho vay bên liên quan",
}
SOURCES = [
    {"name":"NHNN – Cổng dữ liệu", "url":"https://data.sbv.gov.vn/", "coverage":"Tỷ giá trung tâm, liên ngân hàng, tín dụng, tiền gửi", "mode":"manual"},
    {"name":"HOSE", "url":"https://www.hsx.vn/", "coverage":"Công bố doanh nghiệp niêm yết", "mode":"manual"},
    {"name":"HNX – Trái phiếu DN", "url":"https://cbonds.hnx.vn/", "coverage":"Trái phiếu, tình trạng, công bố", "mode":"manual"},
    {"name":"World Bank – Việt Nam", "url":"https://data.worldbank.org/country/vn", "coverage":"Vĩ mô hàng năm (không phải dữ liệu NHNN theo ngày)", "mode":"api"},
    {"name":"Cổng đăng ký doanh nghiệp", "url":"https://dangkykinhdoanh.gov.vn/", "coverage":"Thông tin đăng ký công khai; không mặc định xác định UBO", "mode":"manual"},
]
LIMITATIONS = [
    "Cảnh báo sàng lọc theo ngưỡng nghiên cứu thử nghiệm, không phải kết luận vi phạm, xếp hạng tín dụng hay ngưỡng pháp lý.",
    "Nguồn và số liệu do người dùng/agent cung cấp; hệ thống chưa độc lập đối chiếu nội dung tài liệu gốc.",
    "Không dùng chỉ tiêu cho vay/tiền gửi gần đúng để kết luận LDR theo quy định. Không suy diễn CAR, LCR, NSFR khi thiếu cấu phần.",
    "Thiếu dữ liệu không đồng nghĩa không có rủi ro. Không tự kết luận gian lận, sở hữu chéo hay người hưởng lợi cuối cùng.",
]

def text(value, label, maxlen=500):
    if not isinstance(value, str) or not value.strip() or len(value) > maxlen:
        raise ValueError(f"{label}: cần văn bản không rỗng (tối đa {maxlen} ký tự)")
    return value.strip()

def iso(value, label):
    if not isinstance(value, str):
        raise ValueError(f"{label}: cần ngày YYYY-MM-DD")
    try:
        d = date.fromisoformat(value)
    except ValueError:
        raise ValueError(f"{label}: cần ngày YYYY-MM-DD") from None
    if d.isoformat() != value:
        raise ValueError(f"{label}: cần ngày YYYY-MM-DD")
    return d

def number(value, label):
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)) or len(str(value)) > 60:
        raise ValueError(f"{label}: số không hợp lệ")
    try:
        val = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"{label}: số không hợp lệ") from None
    if not val.is_finite() or abs(val) > Decimal("1e22") or (val and abs(val) < Decimal("1e-12")):
        raise ValueError(f"{label}: ngoài miền giá trị hữu hạn")
    return val

def url(value):
    result = text(value, "source.url", 2000)
    p = urlsplit(result)
    if p.scheme != "https" or not p.hostname or p.username or p.password or any(c.isspace() for c in result):
        raise ValueError("source.url: cần URL HTTPS công khai, không kèm thông tin đăng nhập")
    return result

def array(value, label, min_size=0, max_size=100):
    if not isinstance(value, list) or not min_size <= len(value) <= max_size:
        raise ValueError(f"{label}: cần danh sách từ {min_size}–{max_size} phần tử")
    if not all(isinstance(item, dict) for item in value):
        raise ValueError(f"{label}: mỗi phần tử phải là object")
    return value

def fmt(value):
    return format(value.quantize(Decimal("0.01")), "f") if value is not None else None

def analyze(case):
    """Validate and analyze normalized facts, retaining all input evidence."""
    if not isinstance(case, dict) or len(json.dumps(case, ensure_ascii=False, default=str)) > MAX_INPUT:
        raise ValueError("Hồ sơ phải là object JSON, tối đa 200 KB")
    if case.get("schema_version") != VERSION:
        raise ValueError(f"schema_version phải là {VERSION}")
    subject = text(case.get("subject"), "subject", 200)
    kind = case.get("kind")
    if kind not in ("company", "bank"):
        raise ValueError("kind phải là company hoặc bank")
    scope = text(case.get("scope"), "scope", 100)
    demo = case.get("demo", False)
    if not isinstance(demo, bool):
        raise ValueError("demo phải là boolean")
    as_of = iso(case.get("data_as_of"), "data_as_of")
    sources = {}
    for s in array(case.get("sources"), "sources", 1, 100):
        sid = text(s.get("id"), "source.id", 80)
        if sid in sources:
            raise ValueError(f"Trùng nguồn: {sid}")
        sources[sid] = {"id":sid, "title":text(s.get("title"), "source.title"),
                        "url":url(s.get("url")), "published":iso(s.get("published"), "source.published").isoformat()}
        if iso(s["published"], "source.published") > as_of:
            raise ValueError("Nguồn công bố sau ngày chốt dữ liệu")
    def evidence(item):
        sid = item.get("source_id")
        if not isinstance(sid, str) or sid not in sources:
            raise ValueError("source_id không tồn tại")
        return {"source_id":sid, "section":text(item.get("section"), "section"),
                "url":sources[sid]["url"]}
    periods = []
    seen = set()
    for p in array(case.get("periods"), "periods", 1, 20):
        start, end = iso(p.get("start"), "start"), iso(p.get("end"), "end")
        if start > end or end > as_of or end in seen:
            raise ValueError("Kỳ báo cáo trùng hoặc ngày không hợp lệ")
        seen.add(end)
        facts = {}
        for f in array(p.get("facts"), "facts", 1, len(MONEY)):
            key = f.get("metric")
            if not isinstance(key, str) or key not in MONEY or key in facts:
                raise ValueError(f"Chỉ tiêu không hỗ trợ hoặc bị trùng: {key}")
            if kind == "company" and key in BANK:
                raise ValueError("Không trộn chỉ tiêu ngân hàng với doanh nghiệp")
            val = number(f.get("value"), key)
            if f.get("unit") != "million_vnd":
                raise ValueError(f"{key}: chuẩn hóa về million_vnd (triệu đồng)")
            if key not in SIGNED and val < 0:
                raise ValueError(f"{key}: không được âm")
            ev = evidence(f)
            if iso(sources[ev["source_id"]]["published"], "published") < end:
                raise ValueError(f"{key}: nguồn công bố trước ngày/kỳ số liệu")
            facts[key] = {"value":val, **ev}
        for small, big in (("npl","gross_loans"),("group2_loans","gross_loans"),
                           ("current_assets","assets"),("current_liabilities","liabilities")):
            if small in facts and big in facts and facts[small]["value"] > facts[big]["value"]:
                raise ValueError(f"{small} lớn hơn {big}: kiểm tra phạm vi hoặc đơn vị")
        if all(k in facts for k in ("npl","group2_loans","gross_loans")):
            if facts["npl"]["value"] + facts["group2_loans"]["value"] > facts["gross_loans"]["value"]:
                raise ValueError("Tổng nợ nhóm 2–5 lớn hơn cho vay gộp")
        periods.append({"start":start, "end":end, "facts":facts})
    periods.sort(key=lambda p:p["end"])
    latest = periods[-1]
    facts = latest["facts"]
    metrics, alerts, missing = [], [], []
    def vals(*keys):
        return [facts[k]["value"] for k in keys]
    def signal(code, title, keys, calc, condition, threshold, action, unit="%", comparison=None):
        inp = {k:facts[k] for k in keys if k in facts}
        ev = [{"metric": k, "value":str(v["value"]), **{x:v[x] for x in ("source_id","section","url")}} for k,v in inp.items()]
        if not all(k in facts for k in keys):
            missing.append({"code":code,"title":title,"missing":[LABELS[k] for k in keys if k not in facts]})
            return
        value = calc(*vals(*keys))
        if value is None:
            missing.append({"code":code,"title":title,"missing":["Mẫu số không dương hoặc chỉ tiêu không áp dụng"]})
            return
        flagged = condition(value)
        item = {"code":code,"title":title,"value":fmt(value),"unit":unit,"flagged":flagged,
                "threshold":threshold,"evidence":ev,"action":action}
        metrics.append(item)
        if flagged:
            alerts.append(item)
    def pct(a,b):
        return a/b*100 if b > 0 else None
    def ratio(a,b):
        return a/b if b > 0 else None
    with localcontext() as ctx:
        ctx.prec = 40
        signal("negative_equity","Vốn chủ sở hữu",["equity"],lambda e:e,lambda e:e<=0,
               "≤ 0 triệu đồng","Đối chiếu lỗ lũy kế và khả năng hoạt động liên tục.","triệu đồng")
        if kind == "company":
            signal("current_ratio","Thanh toán hiện hành",["current_assets","current_liabilities"],ratio,lambda v:v<1,
                   "< 1 lần","Rà soát kỳ hạn công nợ, vốn lưu động và nguồn thanh toán.","lần")
            signal("leverage","Nợ / Tổng tài sản",["liabilities","assets"],pct,lambda v:v>=70,
                   "≥ 70%","Xác minh cơ cấu nợ, lịch trả nợ và tài sản có khả năng thu hồi.")
            signal("cash_profit_gap","Dòng tiền KD / LNST",["operating_cashflow","profit"],pct,lambda v:v<50,
                   "< 50% khi LNST dương","Kiểm tra phải thu, tồn kho và chất lượng lợi nhuận.")
            signal("negative_cfo","Dòng tiền kinh doanh",["operating_cashflow"],lambda c:c,lambda c:c<0,
                   "< 0 triệu đồng","Kiểm tra cơ cấu tài trợ và khả năng tự tạo tiền.","triệu đồng")
            signal("interest_coverage","EBIT / Chi phí lãi vay",["ebit","interest_expense"],ratio,lambda v:v<1.5,
                   "< 1,5 lần","Kiểm tra khả năng trả lãi và nghĩa vụ nợ đến hạn.","lần")
        else:
            signal("npl","Tỷ lệ nợ nhóm 3–5",["npl","gross_loans"],pct,lambda v:v>=3,
                   "≥ 3% (ngưỡng nghiên cứu)","Đối chiếu phân loại nợ, cơ cấu nợ và thuyết minh.")
            signal("group2","Tỷ lệ nợ nhóm 2",["group2_loans","gross_loans"],pct,lambda v:v>=3,
                   "≥ 3%","Theo dõi chuyển nhóm và nợ tái cơ cấu.")
            signal("coverage","Bao phủ nợ nhóm 3–5",["loan_loss_reserves","npl"],pct,lambda v:v<100,
                   "< 100%","Rà soát phạm vi dự phòng và mức độ thu hồi TSĐB.")
            signal("loan_deposit_proxy","Cho vay gộp / Tiền gửi KH (proxy)",["gross_loans","customer_deposits"],pct,lambda v:v>=100,
                   "≥ 100%; không phải LDR pháp lý","Xem xét cấu trúc kỳ hạn và nguồn vốn khác.")
            signal("related_party","Cho vay bên liên quan / Cho vay gộp",["related_party_loans","gross_loans"],pct,lambda v:v>=5,
                   "≥ 5% (ngưỡng nghiên cứu)","Đối chiếu định nghĩa bên liên quan, phạm vi công bố.")
        if len(periods)>1:
            prior = periods[-2]
            key = "npl" if kind=="bank" else "receivables"
            base = "gross_loans" if kind=="bank" else "revenue"
            # Annual / same-duration year-on-year comparison only, not cumulative vs standalone.
            comparable = ((latest["end"]-prior["end"]).days in range(364,367)
                          and abs((latest["end"]-latest["start"]).days-(prior["end"]-prior["start"]).days)<=2
                          and latest["start"].month == prior["start"].month and latest["end"].month == prior["end"].month)
            if comparable and all(k in latest["facts"] and k in prior["facts"] for k in (key,base)):
                now, old = [p["facts"] for p in (latest,prior)]
                if old[key]["value"]>0 and old[base]["value"]>0:
                    delta=(now[key]["value"]/old[key]["value"]-now[base]["value"]/old[base]["value"])*100
                    ev=[{"metric":k,"period_end":p["end"].isoformat(),"value":str(p["facts"][k]["value"]),
                         **{x:p["facts"][k][x] for x in ("source_id","section","url")}} for p in (prior,latest) for k in (key,base)]
                    item={"code":"disproportionate_growth","title":"Tăng trưởng nợ xấu trừ tăng trưởng cho vay" if kind=="bank" else "Tăng trưởng phải thu trừ tăng trưởng doanh thu",
                          "value":fmt(delta),"unit":"điểm %","flagged":delta>=20,"threshold":"≥ 20 điểm %",
                          "evidence":ev,"action":"Đối chiếu biến động và nguyên nhân qua thuyết minh."}
                    metrics.append(item)
                    if item["flagged"]: alerts.append(item)
                else:
                    missing.append({"code":"growth","title":"So sánh tăng trưởng","missing":["Mẫu kỳ trước không dương"]})
            else:
                missing.append({"code":"growth","title":"So sánh tăng trưởng","missing":["Cần hai kỳ tương đương cùng kỳ năm trước và đủ chỉ tiêu"]})
    relations=[]
    for r in array(case.get("relations",[]), "relations", 0, 100):
        state=r.get("status")
        if state not in ("reported","hypothesis"):
            raise ValueError("Quan hệ phải là reported (theo tài liệu) hoặc hypothesis (giả thuyết)")
        relations.append({"from":text(r.get("from"),"from",200),"to":text(r.get("to"),"to",200),
                          "type":text(r.get("type"),"type",100),"status":state,**evidence(r)})
    # Input digest enables repro without persisting sensitive data.
    digest=hashlib.sha256(json.dumps(case,sort_keys=True,ensure_ascii=False,default=str,separators=(",",":")).encode()).hexdigest()
    return {"schema_version":VERSION,"subject":subject,"kind":kind,"scope":scope,"demo":demo,
            "data_as_of":as_of.isoformat(),"period_end":latest["end"].isoformat(),"input_sha256":digest,
            "metrics":metrics,"alerts":alerts,"unavailable":missing,"relations":relations,
            "sources":list(sources.values()),"limitations":LIMITATIONS,
            "assessment":"needs_review" if alerts else ("insufficient_data" if missing else "no_threshold_triggered")}

def report(result):
    """Human-readable plain-text report with evidence trail."""
    lines=[f"# HỒ SƠ SÀNG LỌC: {result['subject']}",
           f"Kỳ: {result['period_end']} | Ngày dữ liệu: {result['data_as_of']} | Phạm vi: {result['scope']}",
           "DỮ LIỆU GIẢ LẬP – KHÔNG SỬ DỤNG ĐỂ RA QUYẾT ĐỊNH" if result["demo"] else "Dữ liệu cung cấp, chưa xác minh độc lập.",
           f"Phiên bản: {VERSION} | SHA256: {result['input_sha256']}",
           f"\n## Tín hiệu: {len(result['alerts'])}/{len(result['metrics'])} chỉ tiêu tính được"]
    for m in result["metrics"]:
        lines.append(f"- {m['title']}: {m['value']} {m['unit']} | {'CẦN KIỂM TRA' if m['flagged'] else 'Không vượt ngưỡng thử nghiệm'} | {m['threshold']}")
        if m["flagged"]: lines.append(f"  Hành động: {m['action']}")
        for e in m["evidence"]:
            lines.append(f"  Nguồn [{e['source_id']}]: {e['metric']} = {e['value']} triệu đồng; {e.get('period_end','kỳ hiện tại')}; {e['section']}")
    lines.append("\n## Không đủ dữ liệu")
    lines.extend(f"- {m['title']}: {', '.join(m['missing'])}" for m in result["unavailable"])
    lines.append("\n## Quan hệ")
    lines.extend(f"- {r['from']} → {r['to']} | {r['type']} | {r['status']} | [{r['source_id']}] {r['section']}" for r in result["relations"])
    lines.append("\n## Nguồn")
    lines.extend(f"- [{s['id']}] {s['title']} ({s['published']}): {s['url']}" for s in result["sources"])
    lines.append("\n## Giới hạn")
    lines.extend(f"- {x}" for x in result["limitations"])
    return "\n".join(lines)+"\n"
