import { useState } from "react";

const fields = {
  company: [
    ["assets","Tổng tài sản"],["liabilities","Nợ phải trả"],["equity","Vốn chủ sở hữu"],
    ["current_assets","Tài sản ngắn hạn"],["current_liabilities","Nợ ngắn hạn"],["revenue","Doanh thu"],
    ["profit","Lợi nhuận sau thuế"],["operating_cashflow","Dòng tiền kinh doanh"],["ebit","EBIT"],
    ["interest_expense","Chi phí lãi vay"],["receivables","Phải thu"],["inventory","Hàng tồn kho"]
  ],
  bank: [
    ["assets","Tổng tài sản"],["liabilities","Nợ phải trả"],["equity","Vốn chủ sở hữu"],
    ["profit","Lợi nhuận sau thuế"],["gross_loans","Cho vay khách hàng gộp"],["npl","Nợ nhóm 3–5"],
    ["group2_loans","Nợ nhóm 2"],["loan_loss_reserves","Dự phòng cho vay KH"],["customer_deposits","Tiền gửi KH"],
    ["related_party_loans","Cho vay bên liên quan"]
  ],
} as const;

type Kind = keyof typeof fields;
type Value = {value:string; section:string};
const input = "w-full rounded-md border border-border bg-background p-2 text-sm";
const emptyPeriod = () => ({start:"",end:"",title:"",url:"",published:"",values:{} as Record<string,Value>});
type Period = ReturnType<typeof emptyPeriod>;

export function VietnamCaseEditor({onCreate,onClose}:{onCreate:(raw:string)=>void;onClose:()=>void}) {
  const [kind,setKind]=useState<Kind>("bank");
  const [subject,setSubject]=useState("");
  const [scope,setScope]=useState("Hợp nhất");
  const [asOf,setAsOf]=useState("");
  const [periods,setPeriods]=useState<Period[]>([emptyPeriod()]);
  const [error,setError]=useState("");
  function update(i:number,key:Exclude<keyof Period,"values">,v:string){
    setPeriods(prev=>prev.map((p,j)=>i===j?{...p,[key]:v}:p));
  }
  function updateValue(i:number,metric:string,key:keyof Value,value:string){
    setPeriods(prev=>prev.map((p,j)=>i!==j?p:{...p,values:{...p.values,[metric]:{...{value:"",section:""},...p.values[metric],[key]:value}}}));
  }
  function create(){
    setError("");
    const facts=periods.map((p,i)=>fields[kind].filter(([metric])=>p.values[metric]?.value.trim()).map(([metric])=>{
      const v=p.values[metric];
      if(!/^[+-]?(?:\d+(?:\.\d+)?|\.\d+)$/.test(v.value.trim())||!v.section.trim())throw new Error("Số phải dùng dấu chấm thập phân, không phân cách hàng nghìn; nhập vị trí nguồn cho từng chỉ tiêu.");
      return {metric,value:v.value.trim(),unit:"million_vnd",source_id:"S"+(i+1),section:v.section.trim()};
    }));
    if(facts.some(f=>!f.length))throw new Error("Mỗi kỳ cần ít nhất một chỉ tiêu.");
    onCreate(JSON.stringify({schema_version:"vn-risk/v1",subject,kind,scope,demo:false,data_as_of:asOf,
      sources:periods.map((p,i)=>({id:"S"+(i+1),title:p.title,url:p.url,published:p.published})),
      periods:periods.map((p,i)=>({start:p.start,end:p.end,facts:facts[i]})),relations:[]},null,2));
  }
  return <form className="space-y-4 rounded-xl border border-border bg-background p-4" onSubmit={e=>{e.preventDefault();try{create();}catch(err){setError(err instanceof Error?err.message:String(err));}}}>
    <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="font-semibold">Tạo hồ sơ thực từ tài liệu công khai</h3><button type="button" onClick={onClose} className="rounded-md border px-3 py-1 text-sm">Đóng</button></div>
    <p className="text-xs text-muted-foreground">Không dùng dữ liệu nội bộ hoặc cá nhân. Đơn vị triệu VND. Ô trống = chưa có số liệu; số 0 = xác nhận bằng nguồn. Mỗi kỳ sử dụng một tài liệu; chỉnh JSON nếu cần nhiều nguồn.</p>
    <div className="grid gap-3 md:grid-cols-2">
      <label className="text-sm">Loại tổ chức<select className={input} value={kind} onChange={e=>setKind(e.target.value as Kind)}><option value="bank">Ngân hàng</option><option value="company">Doanh nghiệp phi tài chính</option></select></label>
      <label className="text-sm">Tên pháp lý / mã chứng khoán<input className={input} required maxLength={200} value={subject} onChange={e=>setSubject(e.target.value)}/></label>
      <label className="text-sm">Phạm vi báo cáo<select className={input} value={scope} onChange={e=>setScope(e.target.value)}><option>Hợp nhất</option><option>Riêng lẻ</option></select></label>
      <label className="text-sm">Ngày chốt thông tin<input className={input} type="date" required value={asOf} onChange={e=>setAsOf(e.target.value)}/></label>
    </div>
    {periods.map((period,i)=><fieldset key={i} className="space-y-3 rounded-lg border border-border p-3">
      <legend className="px-1 text-sm font-medium">Kỳ {i+1}</legend>
      <div className="grid gap-3 md:grid-cols-2">
        {([["start","Bắt đầu kỳ","date"],["end","Kết thúc kỳ","date"],["title","Tên tài liệu","text"],["url","URL tài liệu HTTPS","url"],["published","Ngày công bố","date"]] as const).map(([key,label,type])=><label key={key} className="text-sm">{label}<input className={input} required type={type} value={period[key]} onChange={e=>update(i,key,e.target.value)}/></label>)}
      </div>
      <div className="grid gap-2">
        <div className="grid grid-cols-[1fr_0.8fr_1fr] gap-2 text-xs text-muted-foreground"><span>Chỉ tiêu</span><span>Triệu VND</span><span>Trang / mục</span></div>
        {fields[kind].map(([metric,label])=><div key={metric} className="grid grid-cols-[1fr_0.8fr_1fr] items-center gap-2 text-xs"><label htmlFor={`vn-${i}-${metric}`}>{label}</label><input id={`vn-${i}-${metric}`} className={input} inputMode="decimal" placeholder="—" value={period.values[metric]?.value||""} onChange={e=>updateValue(i,metric,"value",e.target.value)}/><input className={input} aria-label={`${label} - trang/mục kỳ ${i+1}`} placeholder="Trang / mục" value={period.values[metric]?.section||""} onChange={e=>updateValue(i,metric,"section",e.target.value)}/></div>)}
      </div>
      {i>0&&<button type="button" className="text-xs text-muted-foreground underline" onClick={()=>setPeriods(prev=>prev.filter((_,n)=>n!==i))}>Bỏ kỳ này</button>}
    </fieldset>)}
    {periods.length<2&&<button className="rounded-md border px-3 py-2 text-sm" type="button" onClick={()=>setPeriods(prev=>[...prev,emptyPeriod()])}>+ Thêm kỳ cùng kỳ năm trước</button>}
    {error&&<p role="alert" className="text-sm text-red-600">{error}</p>}
    <div className="flex justify-end"><button type="submit" className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground">Tạo JSON để phân tích</button></div>
  </form>;
}
