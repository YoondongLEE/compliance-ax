import asyncio,json,sys,time,os
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from src.core import ROOT,connect
async def main():
    db=connect()
    batch=db.execute("select batch from product_requests order by id limit 1").fetchone()[0]
    cert,model=db.execute("select cert,model from product_recalls where cert<>'' and model<>'' limit 1").fetchone()
    events=[]
    params=StdioServerParameters(command=sys.executable,args=["-m","mcp_server.server"],cwd=str(ROOT),env={k:v for k,v in os.environ.items() if k in ["AX_DB","PATH","HOME","PYTHONPATH"]})
    async with stdio_client(params) as (r,w),ClientSession(r,w) as s:
        protocol=(await s.initialize()).protocolVersion
        names=[t.name for t in (await s.list_tools()).tools]
        async def call(name,**args):
            t=time.perf_counter();result=await s.call_tool(name,args)
            events.append(dict(tool=name,input=args,error=result.isError,ms=round(1000*(time.perf_counter()-t),2),output=[c.model_dump(mode="json",exclude_none=True) for c in result.content]))
            return result
        await call("get_pending_products",limit_rows=2)
        await call("lookup_certification",cert=cert)
        await call("lookup_recall",cert=cert,model=model)
        await call("get_compliance_rules")
        await call("validate_product",request_id=1)
        result=await call("run_batch_validation",batch=batch)
        rid=json.loads(result.content[0].text)["run"]
        for name in ["get_validation_summary","analyze_error_patterns","get_review_queue","export_review_report"]: await call(name,run_id=rid)
        await call("get_review_queue",run_id=rid,state="HOLD",limit_rows=2)
        await call("get_pending_products",limit_rows=101)
        assert all(not e["error"] for e in events[:-1]) and events[-1]["error"]
    (ROOT/"reports/mcp.json").write_text(json.dumps(dict(protocol=protocol,tools=names,events=events),ensure_ascii=False,indent=2))
    print(protocol,len(names),len(events))
if __name__=="__main__":asyncio.run(main())

