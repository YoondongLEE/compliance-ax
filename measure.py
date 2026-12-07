import json,platform,sqlite3,statistics,tempfile
from src.core import *
with closing(connect()) as original:
    rid=original.execute("select min(id) from validation_runs").fetchone()[0]
    df=pd.read_csv(ROOT/"data/sample/requests.csv",dtype=str,keep_default_na=False)
    truth=pd.read_csv(ROOT/"data/sample/truth.csv",keep_default_na=False).set_index("sku")
    predictions=rows(original,"""select p.sku,r.state,group_concat(i.code) issues from validation_results r join product_requests p on p.id=r.request left join validation_issues i on i.result=r.id where r.run=? group by r.id""",(rid,))
    def score(code=None):
        tp=fp=fn=tn=0
        for r in predictions:
            targets=set(filter(None,truth.loc[r["sku"],"issues"].split("|")))
            predicted=set(filter(None,(r["issues"] or "").split(",")))
            y,z=(bool(targets),bool(predicted)) if code is None else (code in targets,code in predicted)
            tp+=y and z;tn+=not y and not z;fp+=z and not y;fn+=y and not z
        def div(a,b): return a/b if b else None
        return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=div(tp,tp+fp),recall=div(tp,tp+fn),f1=div(2*tp,2*tp+fp+fn),fpr=div(fp,fp+tn))
    times={}
    for n in [100,1000]:
        durations=[]
        for repeat in range(5):
            temp=tempfile.TemporaryDirectory();clone=sqlite3.connect(Path(temp.name)/"benchmark.db");original.backup(clone);clone.row_factory=sqlite3.Row
            for table in ["validation_issues","validation_results","validation_runs"]:clone.execute("delete from "+table)
            clone.commit();b=submit(clone,df.sample(n,random_state=42) if n<1000 else df);t=time.perf_counter();run(clone,b);durations.append(time.perf_counter()-t);clone.close();temp.cleanup()
        dt=statistics.median(durations);times[n]=dict(seconds=durations,median=dt,per_second=n/dt)
    out=dict(environment=platform.platform(),python=platform.python_version(),timing_disk=times,file_run_seconds=original.execute("select seconds from validation_runs where id=?",(rid,)).fetchone()[0],states=Counter(r["state"] for r in predictions),binary=score(),rules={k:score(k) for k in RULES},patterns=rows(original,(ROOT/"sql/patterns.sql").read_text(),(rid,)),categories=rows(original,(ROOT/"sql/categories.sql").read_text(),(rid,)))
    (ROOT/"reports/metrics.json").write_text(json.dumps(out,ensure_ascii=False,indent=2))
    print(out["states"],out["binary"],out["patterns"],out["categories"][:3],out["file_run_seconds"],times)

