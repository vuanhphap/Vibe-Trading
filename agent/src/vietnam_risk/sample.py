"""Synthetic data only. No real bank/customer or private data."""
from .analysis import VERSION

def demo_case(kind="bank"):
    values = ({"assets":300000,"liabilities":280000,"equity":20000,"gross_loans":210000,
               "npl":7800,"group2_loans":8600,"loan_loss_reserves":5000,
               "customer_deposits":190000,"related_party_loans":4000}
              if kind=="bank" else
              {"assets":100000,"liabilities":76000,"equity":24000,"current_assets":35000,
               "current_liabilities":43000,"profit":7800,"operating_cashflow":-3000,
               "interest_expense":4000,"ebit":5000,"revenue":65000,"receivables":27000})
    return {"schema_version":VERSION,"subject":"Ngân hàng giả lập A" if kind=="bank" else "Doanh nghiệp giả lập B",
            "kind":kind,"scope":"Hợp nhất","demo":True,"data_as_of":"2026-04-01",
            "sources":[{"id":"DEMO","title":"DỮ LIỆU GIẢ LẬP – không có tài liệu thực","url":"https://example.invalid/demo","published":"2026-03-31"}],
            "periods":[{"start":"2025-01-01","end":"2025-12-31","facts":[{"metric":k,"value":str(v),
                        "unit":"million_vnd","source_id":"DEMO","section":"BCTC giả lập"} for k,v in values.items()]}],
            "relations":[{"from":"Tổ chức giả lập X","to":"Tổ chức giả lập Y","type":"Có cùng cổ đông (ví dụ)",
                          "status":"hypothesis","source_id":"DEMO","section":"Quan hệ giả lập"}]}
