"""Authenticated, read-only research endpoints for Vietnam."""
import json
from fastapi import Depends, FastAPI, HTTPException, Request
from src.vietnam_risk.analysis import analyze, report, SOURCES, MAX_INPUT
from src.vietnam_risk.sample import demo_case
from src.vietnam_risk.macro import fetch_macro
from fastapi.concurrency import run_in_threadpool

def register_vietnam_risk_routes(app: FastAPI, auth):
    dependencies=[Depends(auth)]
    @app.get("/api/vietnam-risk/template",dependencies=dependencies)
    def template(kind: str="bank"):
        if kind not in ("bank","company"):
            raise HTTPException(400,"kind must be bank or company")
        return demo_case(kind)
    @app.get("/api/vietnam-risk/sources",dependencies=dependencies)
    def sources():
        return SOURCES
    @app.get("/api/vietnam-risk/macro",dependencies=dependencies)
    def macro():
        return fetch_macro()
    @app.post("/api/vietnam-risk/analyze",dependencies=dependencies)
    async def assess(request: Request):
        raw=bytearray()
        async for chunk in request.stream():
            if len(raw)+len(chunk)>MAX_INPUT:
                raise HTTPException(413,"Hồ sơ tối đa 200 KB")
            raw.extend(chunk)
        try:
            case=json.loads(raw)
            result=await run_in_threadpool(analyze,case)
            return {"result":result,"report":report(result)}
        except (ValueError,TypeError,RecursionError,UnicodeError) as exc:
            raise HTTPException(400,str(exc)) from exc
