import { useState, useRef } from "react";
import { request } from "@/lib/api";
import { VietnamCaseEditor } from "./VietnamCaseEditor";
import { AlertTriangle, Download, ExternalLink, FileUp, Landmark, Loader2, RefreshCw, ShieldCheck } from "lucide-react";

type Evidence = {metric:string; value:string; source_id:string; section:string; url:string; period_end?:string};
type Metric = {code:string; title:string; value:string; unit:string; flagged:boolean; threshold:string; action:string; evidence:Evidence[]};
type Source = {id:string; title:string; url:string; published:string};
type Relation = {from:string; to:string; type:string; status:string; source_id:string; section:string; url:string};
type Result = {subject:string; kind:string; scope:string; data_as_of:string; period_end:string; input_sha256:string; demo:boolean; assessment:string; metrics:Metric[]; alerts:Metric[]; unavailable:{code:string; title:string;missing:string[]}[]; relations:Relation[]; sources:Source[]; limitations:string[]};
type Macro = {source:string; retrieved_at:string; note:string; series:{code:string; label:string; unit:string; source_url:string; status:string; source_updated?:string; observations:{year:string; value:string}[]; error?:string}[]};
type SourceCatalog = {name:string; url:string; coverage:string; mode:string};
const button="inline-flex items-center justify-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-sm font-medium hover:bg-muted disabled:opacity-50";
const box="rounded-xl border border-border bg-card p-4";
const format=(value:string)=> Number(value).toLocaleString("vi-VN",{maximumFractionDigits:2});
function save(name:string, content:string, type="text/plain") {
  const url=URL.createObjectURL(new Blob([content],{type}));
  const a=document.createElement("a"); a.href=url; a.download=name; a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function Link({url,children}:{url:string;children:React.ReactNode}) {
  return <a href={url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 text-primary underline underline-offset-2">{children}<ExternalLink size={12}/></a>;
}
export function VietnamRisk() {
  const [raw,setRaw]=useState("");
  const [editor,setEditor]=useState(false);
  const [result,setResult]=useState<Result|null>(null);
  const [report,setReport]=useState("");
  const [macro,setMacro]=useState<Macro|null>(null);
  const [sources,setSources]=useState<SourceCatalog[]>([]);
  const [busy,setBusy]=useState("");
  const [error,setError]=useState("");
  const [tab,setTab]=useState<"risk"|"macro"|"sources">("risk");
  const fileRef=useRef<HTMLInputElement>(null);
  async function run(action:string, fn:()=>Promise<void>) {
    setBusy(action); setError("");
    try { await fn(); } catch(e) { setError(e instanceof Error?e.message:String(e)); }
    finally {setBusy("");}
  }
  const clear=()=>{setResult(null);setReport("");};
  const template=(kind:string)=>run("template",async()=>{
    const data=await request<unknown>("/api/vietnam-risk/template?kind="+kind);
    setRaw(JSON.stringify(data,null,2));clear();setEditor(false);
  });
  const analyze=()=>run("analyze",async()=>{
    clear();
    if(new TextEncoder().encode(raw).length>200000) throw new Error("Hồ sơ vượt giới hạn 200 KB.");
    const payload=JSON.parse(raw);
    const response=await request<{result:Result;report:string}>("/api/vietnam-risk/analyze",{method:"POST",body:JSON.stringify(payload)});
    setResult(response.result);setReport(response.report);
  });
  const loadMacro=()=>run("macro",async()=>setMacro(await request<Macro>("/api/vietnam-risk/macro")));
  const loadSources=()=>run("sources",async()=>setSources(await request<SourceCatalog[]>("/api/vietnam-risk/sources")));
  return <div className="mx-auto max-w-7xl space-y-5 p-4 md:p-8">
    <header className="flex flex-wrap items-center justify-between gap-4">
      <div><div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-muted-foreground"><Landmark size={16}/> Vietnam research / v0.1</div>
      <h1 className="text-2xl font-semibold md:text-3xl">Terminal nghiên cứu rủi ro Việt Nam</h1>
      <p className="mt-2 text-sm text-muted-foreground">Phân tích có nguồn dẫn chứng · Không kết nối giao dịch · Không quyết định cấp tín dụng</p></div>
      <span className="rounded-full border border-emerald-500/40 px-3 py-1 text-xs font-medium text-emerald-600"><ShieldCheck size={14} className="mr-1 inline"/> Research only</span>
    </header>
    <nav className="flex flex-wrap gap-2 border-b border-border pb-3" aria-label="Khu vực nghiên cứu">
      {([["risk","Hồ sơ tài chính"],["macro","Vĩ mô"],["sources","Nguồn dữ liệu"]] as const).map(([id,label])=><button key={id} className={button+(tab===id?" border-primary text-primary":"")} onClick={()=>{setTab(id);setError("");}} disabled={!!busy}>{label}</button>)}
    </nav>
    {error&&<div className="rounded-lg border border-red-500/40 bg-red-500/5 p-3 text-sm text-red-600" role="alert">{error}</div>}
    {busy&&<div role="status" className="flex items-center gap-2 text-sm text-muted-foreground"><Loader2 className="animate-spin" size={16}/> Đang xử lý…</div>}
    {tab==="risk"&&<>
      <section className={box}>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2"><h2 className="font-semibold">01 / Nhập hồ sơ chuẩn hóa</h2><span className="text-xs text-muted-foreground">JSON · triệu VND · tối đa 200 KB</span></div>
        <p className="mb-3 text-sm text-muted-foreground">Tải mẫu giả lập để kiểm tra. Khi nhập hồ sơ thực, thay toàn bộ dữ liệu và nguồn, đặt demo=false. Không nhập dữ liệu nội bộ nếu chưa được phép.</p>
        <div className="mb-3 flex flex-wrap gap-2">
          <button className={button} disabled={!!busy} onClick={()=>setEditor(v=>!v)}>Tạo hồ sơ thực</button>
          <button className={button} disabled={!!busy} onClick={()=>void template("bank")}>Mẫu ngân hàng</button>
          <button className={button} disabled={!!busy} onClick={()=>void template("company")}>Mẫu doanh nghiệp</button>
          <button className={button} disabled={!!busy} onClick={()=>fileRef.current?.click()}><FileUp size={15}/> Nhập JSON</button>
          <button className={button} disabled={!raw||!!busy} onClick={()=>save("vn-risk-case.json",raw,"application/json")}>Tải hồ sơ JSON</button>
          <input type="file" ref={fileRef} accept=".json,application/json" className="hidden" onChange={e=>{
            const f=e.target.files?.[0];e.target.value=""; if(!f)return;
            void run("file",async()=>{if(f.size>200000)throw new Error("Tệp lớn hơn 200 KB");setRaw(await f.text());clear();});
          }}/>
        </div>
        {editor&&<VietnamCaseEditor onClose={()=>setEditor(false)} onCreate={v=>{setRaw(v);clear();setEditor(false);}}/>}
        <textarea aria-label="Hồ sơ JSON" spellCheck={false} value={raw} disabled={!!busy} onChange={e=>{setRaw(e.target.value);clear();}} placeholder="Chọn mẫu hoặc nhập hồ sơ JSON…" className="min-h-48 w-full resize-y rounded-lg border border-border bg-background p-3 font-mono text-xs leading-relaxed" rows={raw?8:5}/>
        <div className="mt-3 flex justify-end"><button onClick={()=>void analyze()} disabled={!raw.trim()||!!busy} className="rounded-lg bg-primary px-5 py-2 text-sm font-semibold text-primary-foreground disabled:opacity-50">Phân tích hồ sơ</button></div>
      </section>
      {result&&<>
        {result.demo&&<div className="rounded-xl border border-amber-500/50 bg-amber-500/10 p-3 text-sm font-semibold text-amber-600">DỮ LIỆU GIẢ LẬP — không phải ngân hàng hoặc doanh nghiệp thực.</div>}
        <section className={box}><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="text-xl font-semibold">{result.subject}</h2><p className="text-sm text-muted-foreground">Kỳ {result.period_end} · {result.scope} · Dữ liệu đến {result.data_as_of}</p></div>
          <button className={button} onClick={()=>save("vn-risk-report.md",report,"text/markdown")}><Download size={15}/> Xuất báo cáo</button></div>
          <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-3">
            {[["Cần kiểm tra",result.alerts.length,"text-amber-600"],["Chỉ tiêu tính được",result.metrics.length,"text-foreground"],["Chưa đủ dữ liệu",result.unavailable.length,"text-muted-foreground"]].map(([label,v,color])=><div className="rounded-lg border border-border p-3" key={label}><div className="text-xs text-muted-foreground">{label}</div><div className={"mt-1 text-3xl font-semibold "+color}>{v}</div></div>)}
          </div>
        </section>
        <section className={box}><h2 className="mb-3 font-semibold">02 / Chỉ tiêu và dấu hiệu cần kiểm tra</h2><div className="space-y-3">
          {[...result.metrics].sort((a,b)=>Number(b.flagged)-Number(a.flagged)).map(m=><details key={m.code} open={m.flagged} className="rounded-lg border border-border p-3">
            <summary className="cursor-pointer"><span className="font-medium">{m.title}</span><span className={"ml-3 font-mono font-semibold "+(m.flagged?"text-amber-600":"")}>{format(m.value)} {m.unit}</span>{m.flagged&&<span className="ml-2 inline-flex items-center gap-1 text-xs text-amber-600"><AlertTriangle size={12}/> Cần kiểm tra</span>}</summary>
            <div className="mt-3 space-y-2 text-sm"><p>Ngưỡng thử nghiệm: {m.threshold}</p>{m.flagged&&<p>{m.action}</p>}
            {m.evidence.map((e,i)=><p key={i} className="text-xs text-muted-foreground"><Link url={e.url}>[{e.source_id}]</Link> {e.metric} = {format(e.value)} triệu đồng · {e.period_end||result.period_end} · {e.section}</p>)}</div>
          </details>)}
          {!result.metrics.length&&<p className="text-sm text-muted-foreground">Chưa có chỉ tiêu đủ điều kiện tính toán.</p>}
        </div></section>
        <section className={box}><h2 className="mb-3 font-semibold">03 / Dữ liệu thiếu & quan hệ</h2>
          {result.unavailable.map(m=><p key={m.code} className="mb-1 text-sm">{m.title}: <span className="text-muted-foreground">{m.missing.join(", ")}</span></p>)}
          <div className="mt-4 space-y-2">{result.relations.map((r,i)=><div key={i} className="rounded-lg border border-border p-3 text-sm"><span className="font-medium">{r.from} → {r.to}</span><p>{r.type} · {r.status==="reported"?"Theo tài liệu, chưa xác minh độc lập":"Giả thuyết cần kiểm chứng"} · <Link url={r.url}>[{r.source_id}]</Link> {r.section}</p></div>)}{!result.relations.length&&<p className="text-sm text-muted-foreground">Chưa cung cấp quan hệ; không đồng nghĩa không tồn tại.</p>}</div>
        </section>
        <section className={box}><h2 className="mb-3 font-semibold">04 / Nguồn & giới hạn</h2>{result.sources.map(s=><p key={s.id} className="mb-2 text-sm"><Link url={s.url}>[{s.id}] {s.title}</Link> · {s.published}</p>)}
        {result.limitations.map(l=><p key={l} className="mb-2 text-xs text-muted-foreground">• {l}</p>)}<p className="break-all font-mono text-[10px] text-muted-foreground">SHA256: {result.input_sha256}</p></section>
      </>}
    </>}
    {tab==="macro"&&<section className={box}><div className="mb-3 flex flex-wrap items-center justify-between gap-2"><div><h2 className="font-semibold">Kinh tế vĩ mô Việt Nam</h2><p className="text-sm text-muted-foreground">World Bank WDI · dữ liệu hàng năm</p></div><button className={button} disabled={!!busy} onClick={()=>void loadMacro()}><RefreshCw size={15}/> Lấy dữ liệu nguồn</button></div>
      {macro?<><p className="mb-4 text-xs text-muted-foreground">{macro.note} · Truy xuất: {new Date(macro.retrieved_at).toLocaleString("vi-VN")}</p><div className="grid gap-3 md:grid-cols-2">{macro.series.map(s=><article className="rounded-lg border border-border p-3" key={s.code}><h3 className="font-medium">{s.label}</h3>{s.observations.length?<><div className="my-2 text-2xl font-semibold">{format(s.observations[0].value)} {s.unit} <span className="text-xs text-muted-foreground">{s.observations[0].year}</span></div><div className="divide-y divide-border">{s.observations.slice(0,7).map(o=><div key={o.year} className="flex justify-between py-1 text-xs"><span>{o.year}</span><span className="font-mono">{format(o.value)}</span></div>)}</div></>:<p className="py-4 text-sm text-amber-600">{s.error||"Không có số liệu"}</p>}<p className="mt-2 text-xs"><Link url={s.source_url}>Dữ liệu gốc</Link> · {s.source_updated||"Chưa rõ ngày cập nhật"}</p></article>)}</div></>:<p className="py-6 text-sm text-muted-foreground">Bấm lấy dữ liệu để truy xuất trực tiếp. Chưa có feed tỷ giá trung tâm/liên ngân hàng theo ngày.</p>}
    </section>}
    {tab==="sources"&&<section className={box}><div className="mb-4 flex items-center justify-between"><h2 className="font-semibold">Danh mục nguồn nghiên cứu</h2><button className={button} disabled={!!busy} onClick={()=>void loadSources()}>Tải danh mục</button></div>{sources.map(s=><div key={s.url} className="border-b border-border py-3 last:border-0"><Link url={s.url}>{s.name}</Link><p className="mt-1 text-sm text-muted-foreground">{s.coverage}</p><p className="text-xs">{s.mode==="api"?"Đã có bộ truy xuất API":"Tra cứu thủ công / chưa tích hợp feed"}</p></div>)}
    </section>}
  </div>;
}
