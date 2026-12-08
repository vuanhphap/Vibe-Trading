"""Regression tests for evidence, units, comparability and risk flags."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from fastapi import FastAPI, Header, HTTPException
from fastapi.testclient import TestClient
from src.vietnam_risk.analysis import analyze, report
from src.vietnam_risk.sample import demo_case
from src.vietnam_risk.macro import fetch_macro
from src.api.vietnam_risk_routes import register_vietnam_risk_routes

class VietnamRiskTests(unittest.TestCase):
    def setUp(self):
        self.bank=demo_case("bank")
        self.company=demo_case("company")

    def test_bank_ratios(self):
        r=analyze(self.bank)
        m={v["code"]:v for v in r["metrics"]}
        self.assertEqual(m["npl"]["value"],"3.71")
        self.assertEqual(m["coverage"]["value"],"64.10")
        self.assertEqual(m["loan_deposit_proxy"]["value"],"110.53")
        self.assertEqual(len(r["alerts"]),4)
        self.assertIn("không phải LDR pháp lý",report(r))
        self.assertTrue(r["demo"])

    def test_company_ratios(self):
        r=analyze(self.company)
        m={v["code"]:v for v in r["metrics"]}
        self.assertEqual(m["current_ratio"]["value"],"0.81")
        self.assertEqual(m["cash_profit_gap"]["value"],"-38.46")
        self.assertEqual(m["interest_coverage"]["value"],"1.25")
        self.assertEqual(len(r["alerts"]),5)

    def test_missing_not_zero(self):
        self.bank["periods"][0]["facts"]=[{"metric":"gross_loans","value":"0","unit":"million_vnd","source_id":"DEMO","section":"x"}]
        r=analyze(self.bank)
        self.assertEqual(r["assessment"],"insufficient_data")
        self.assertEqual(r["metrics"],[])
        self.assertGreater(len(r["unavailable"]),0)

    def test_zero_denominator(self):
        facts=self.bank["periods"][0]["facts"]
        for f in facts:
            if f["metric"]=="npl": f["value"]="0"
        r=analyze(self.bank)
        self.assertTrue(any(x["code"]=="coverage" for x in r["unavailable"]))

    def test_invalid(self):
        for metric, key, value in [("npl","unit","VND"),("npl","value","NaN"),("npl","value",True),
                                   ("npl","value","9999999"),("npl","source_id","missing"),
                                   ("npl","value","-10"),("npl","value","1e999")]:
            with self.subTest(metric=metric,key=key,value=value):
                c=deepcopy(self.bank)
                next(f for f in c["periods"][0]["facts"] if f["metric"]==metric)[key]=value
                with self.assertRaises(ValueError): analyze(c)

    def test_duplicate_and_future(self):
        c=deepcopy(self.bank)
        c["periods"][0]["facts"].append(c["periods"][0]["facts"][0])
        with self.assertRaises(ValueError): analyze(c)
        c=deepcopy(self.bank);c["sources"][0]["published"]="2027-01-01"
        with self.assertRaises(ValueError): analyze(c)
        c=deepcopy(self.bank);c["sources"][0]["published"]="2025-10-01"
        with self.assertRaises(ValueError): analyze(c)
        c=deepcopy(self.bank);c["sources"][0]["url"]="javascript:alert(1)"
        with self.assertRaises(ValueError): analyze(c)

    def test_yoy_growth_and_evidence(self):
        c=deepcopy(self.bank)
        prior=deepcopy(c["periods"][0]);prior.update(start="2024-01-01",end="2024-12-31")
        for f in prior["facts"]:
            if f["metric"]=="npl":f["value"]="3000"
            if f["metric"]=="gross_loans":f["value"]="200000"
        c["periods"].append(prior)
        m=next(m for m in analyze(c)["metrics"] if m["code"]=="disproportionate_growth")
        self.assertEqual(m["value"],"155.00")
        self.assertEqual(len(m["evidence"]),4)
        prior["start"]="2024-07-01"
        self.assertFalse(any(m["code"]=="disproportionate_growth" for m in analyze(c)["metrics"]))

    def test_relationships_and_reproducibility(self):
        r=analyze(self.bank)
        self.assertEqual(r["relations"][0]["status"],"hypothesis")
        self.assertEqual(r["input_sha256"],analyze(deepcopy(self.bank))["input_sha256"])
        self.bank["relations"][0]["status"]="verified"
        with self.assertRaises(ValueError): analyze(self.bank)

    def test_macro_fail_closed(self):
        with patch("src.vietnam_risk.macro.build_opener",side_effect=OSError("network")):
            result=fetch_macro()
        self.assertEqual(len(result["series"]),4)
        self.assertTrue(all(r["status"]=="unavailable" and r["observations"]==[] for r in result["series"]))

    def test_api_auth_and_bounds(self):
        def auth(authorization: str|None=Header(None)):
            if authorization!="Bearer test":raise HTTPException(401)
        app=FastAPI();register_vietnam_risk_routes(app,auth)
        client=TestClient(app)
        headers={"Authorization":"Bearer test"}
        self.assertEqual(client.get("/api/vietnam-risk/template").status_code,401)
        self.assertEqual(client.post("/api/vietnam-risk/analyze",json=self.bank).status_code,401)
        self.assertEqual(client.get("/api/vietnam-risk/template?kind=invalid",headers=headers).status_code,400)
        response=client.post("/api/vietnam-risk/analyze",json=self.bank,headers=headers)
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.json()["result"]["alerts"]),4)
        self.assertEqual(client.post("/api/vietnam-risk/analyze",content=b"x"*200001,headers=headers).status_code,413)
        self.assertEqual(client.post("/api/vietnam-risk/analyze",content=b"{",headers=headers).status_code,400)

    def test_agent_tool_contract(self):
        from src.tools.vietnam_risk_tool import VietnamRiskTool
        t=VietnamRiskTool()
        self.assertTrue(t.is_readonly)
        self.assertEqual(json.loads(t.execute(case=self.company))["status"],"ok")
        self.assertEqual(json.loads(t.execute(case={}))["status"],"error")

if __name__=="__main__":
    unittest.main()
