import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { VietnamRisk } from "../VietnamRisk";
import { request } from "@/lib/api";
vi.mock("@/lib/api",()=>({request:vi.fn()}));
const api=vi.mocked(request);
describe("Vietnam risk workspace",()=>{
  it("loads a synthetic case, analyzes, renders missing inputs and evidence, and clears stale result on edit",async()=>{
    api.mockReset();
    api.mockResolvedValueOnce({demo:true,subject:"Synthetic"})
      .mockResolvedValueOnce({result:{demo:true,subject:"Synthetic",period_end:"2025-12-31",data_as_of:"2026-04-01",scope:"Hợp nhất",
        metrics:[{code:"npl",title:"Tỷ lệ nợ nhóm 3–5",value:"3.71",unit:"%",flagged:true,threshold:"≥ 3%",action:"Kiểm tra",
          evidence:[{metric:"npl",value:"7800",source_id:"S1",section:"Note 8",url:"https://example.invalid"}]}],
        alerts:[{code:"npl"}],unavailable:[{code:"coverage",title:"Bao phủ",missing:["Dự phòng"]}],relations:[],sources:[],limitations:[],input_sha256:"test"},
        report:"synthetic"});
    render(<VietnamRisk/>);
    fireEvent.click(screen.getByRole("button",{name:"Mẫu ngân hàng"}));
    await waitFor(()=>expect((screen.getByLabelText("Hồ sơ JSON") as HTMLTextAreaElement).value).toContain("Synthetic"));
    fireEvent.click(screen.getByRole("button",{name:"Phân tích hồ sơ"}));
    expect(await screen.findByText("Synthetic")).toBeVisible();
    expect(screen.getByText(/DỮ LIỆU GIẢ LẬP/)).toBeVisible();
    expect(screen.getByText(/Dự phòng/)).toBeVisible();
    expect(screen.getByRole("link",{name:"[S1]"})).toHaveAttribute("href","https://example.invalid");
    fireEvent.change(screen.getByLabelText("Hồ sơ JSON"),{target:{value:"{}"}});
    expect(screen.queryByText("Synthetic")).not.toBeInTheDocument();
  });
  it("renders explicit unavailable macro data rather than substituting zero",async()=>{
    api.mockReset();
    api.mockResolvedValueOnce({source:"World Bank",retrieved_at:"2026-12-08T00:00:00Z",note:"annual",
      series:[{code:"x",label:"GDP",unit:"%",source_url:"https://example.invalid",status:"unavailable",observations:[],error:"Không lấy được dữ liệu"}]});
    render(<VietnamRisk/>);
    fireEvent.click(screen.getByRole("button",{name:"Vĩ mô"}));
    fireEvent.click(screen.getByRole("button",{name:"Lấy dữ liệu nguồn"}));
    expect(await screen.findByText("Không lấy được dữ liệu")).toBeVisible();
  });
});

it("creates a real-data JSON dossier through the guided form, omitting blanks and retaining zero",()=>{
  render(<VietnamRisk/>);
  fireEvent.click(screen.getByRole("button",{name:"Tạo hồ sơ thực"}));
  const fill=(label:string,value:string)=>fireEvent.change(screen.getByLabelText(label),{target:{value}});
  fill("Tên pháp lý / mã chứng khoán","Fictional test issuer");
  fill("Ngày chốt thông tin","2026-04-01");
  fill("Bắt đầu kỳ","2025-01-01");
  fill("Kết thúc kỳ","2025-12-31");
  fill("Tên tài liệu","Report");
  fill("URL tài liệu HTTPS","https://example.invalid/report");
  fill("Ngày công bố","2026-03-31");
  fill("Nợ nhóm 3–5","0");
  fill("Nợ nhóm 3–5 - trang/mục kỳ 1","Note 8");
  fireEvent.click(screen.getByRole("button",{name:"Tạo JSON để phân tích"}));
  const parsed=JSON.parse((screen.getByLabelText("Hồ sơ JSON") as HTMLTextAreaElement).value);
  expect(parsed.demo).toBe(false);
  expect(parsed.periods[0].facts).toEqual([{metric:"npl",value:"0",unit:"million_vnd",source_id:"S1",section:"Note 8"}]);
});
