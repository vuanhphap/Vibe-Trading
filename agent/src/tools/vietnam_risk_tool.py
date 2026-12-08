"""Agent integration with deterministic Vietnam risk screening."""
import json
from src.agent.tools import BaseTool
from src.vietnam_risk.analysis import analyze, report, SOURCES

class VietnamRiskTool(BaseTool):
    name="vietnam_risk_screen"
    description=("Screen a Vietnamese bank or nonfinancial company using normalized, "
                 "source-linked financial facts. Read-only, deterministic research; "
                 "not a lending decision or regulatory assessment. Use the vietnam-risk skill for schema.")
    repeatable=True
    is_readonly=True
    parameters={"type":"object","properties":{
        "case":{"type":"object","description":"vn-risk/v1 normalized dossier from vietnam-risk skill"}
    },"required":["case"]}
    def execute(self, **kwargs):
        try:
            result=analyze(kwargs.get("case"))
            return json.dumps({"status":"ok","result":result,"report":report(result)},ensure_ascii=False)
        except (TypeError,ValueError,RecursionError) as exc:
            return json.dumps({"status":"error","error":str(exc)},ensure_ascii=False)

class VietnamSourcesTool(BaseTool):
    name="vietnam_research_sources"
    description="List starting points for Vietnamese financial research and their integration status; never asserts that a particular issuer's facts have been verified."
    repeatable=True
    is_readonly=True
    parameters={"type":"object","properties":{}}
    def execute(self,**kwargs):
        return json.dumps({"sources":SOURCES},ensure_ascii=False)

class VietnamMacroTool(BaseTool):
    name="vietnam_macro_annual"
    description="Retrieve public annual World Bank WDI GDP, CPI, average VND/USD exchange rate and private credit for Vietnam, with provenance and missing-data status. Not daily SBV data."
    repeatable=True
    is_readonly=True
    parameters={"type":"object","properties":{}}
    def execute(self, **kwargs):
        from src.vietnam_risk.macro import fetch_macro
        return json.dumps(fetch_macro(),ensure_ascii=False)
