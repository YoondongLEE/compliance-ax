"""Create one immutable source snapshot in a fresh database."""
import argparse, hashlib, json, os, re, sqlite3, tempfile
from pathlib import Path
from src.core import ROOT,DB,FIELDS,RULES,key,norm,submit,tokens
import pandas as pd

def write_json(name,obj):
    (ROOT/"reports"/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2,default=str))
def build(folder):
    sources={}
    for f in sorted(Path(folder).glob("*.csv")):
        d=pd.read_csv(f,encoding="cp949",dtype=str,keep_default_na=False)
        sources["cert" if "인증상태" in d else "recall"]=(d,f)
    a,af=sources["cert"]; b,bf=sources["recall"]
    if DB.exists(): raise FileExistsError("새 AX_DB 경로를 지정하세요. 기존 DB를 보존합니다")
    DB.parent.mkdir(parents=True,exist_ok=True)
    handle=tempfile.NamedTemporaryFile(dir=DB.parent,suffix=".building",delete=False);handle.close()
    db=sqlite3.connect(handle.name)
    db.executescript((ROOT/"sql/schema.sql").read_text())
    for table,d in [("raw_certifications",a),("raw_recalls",b)]:
        d.index+=1
        d.to_sql(table,db,index_label="source_row")
    c=pd.DataFrame({k:a[v].map(norm) for k,v in dict(model="모델명",maker="제조사명",category="제품분류코드명",name="제품명",status="인증상태").items()})
    c["cert"]=a["인증번호"].map(key)
    rec=pd.DataFrame(dict(cert=b["인증번호"].map(key),model=b["모델명"].map(norm),hazard=b["위해유형"]))
    c.to_sql("kc_certifications",db,if_exists="append",index_label="id")
    rec.to_sql("product_recalls",db,if_exists="append",index_label="id")
    known=set(c.cert)-{""}
    candidates=[]
    for rid,raw in b["인증번호"].items():
        if key(raw):continue
        # Use exact full reference IDs inside each delimited part; ambiguous glued IDs remain unresolved.
        for part in re.split(r"(?i)<br\s*/?>|[/,;\n]",norm(raw).split("(인증모델")[0]):
            if part.strip() in known: candidates.append((rid,part.strip()))
    db.executemany("insert or ignore into recall_tokens values(?,?)",candidates)
    db.executemany("insert into validation_rules values(?,?,?)",[(k,*v) for k,v in RULES.items()]); db.commit()
    profile={}
    for kind,(d,f) in sources.items():
        ids=d["인증번호"];valid=ids[ids.map(key)!=""]
        normalized=valid.map(key)
        groups=d[ids.map(key)!=""].groupby(ids.map(key))
        profile[kind]=dict(rows=len(d),columns=len(d.columns),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
          fields={k:dict(type="TEXT",missing=int(d[k].str.strip().eq("").sum()),missing_pct=round(100*d[k].str.strip().eq("").mean(),3)) for k in d},
          full_duplicates=int(d.duplicated().sum()),repeated_number_groups=int((normalized.value_counts()>1).sum()),
          conflict_models=int((groups["모델명"].nunique()>1).sum()),conflict_makers=int((groups["제조사명"].nunique()>1).sum()),
          changed_number=int((valid!=normalized).sum()),compound_pattern=int(ids.map(lambda s:len(tokens(s))>1).sum()),
          unparsed_nonblank=int((ids.ne("") & ids.map(key).eq("")).sum()),
          spelling_changes={k:int(d[k].ne(d[k].map(norm)).sum()) for k in ["제조사명","모델명"]},
          distributions={k:d[k].value_counts().to_dict() for k in ["인증상태","제품분류코드명","리콜종류","위해유형"] if k in d})
    rawpairs=set(zip(a["인증번호"],a["모델명"]))
    normpairs=set(zip(c.cert,c.model))
    profile["recall_pair_matching"]=dict(denominator=len(b),raw=sum(bool(key(n) and m.strip() and (n,m) in rawpairs) for n,m in zip(b["인증번호"],b["모델명"])),normalized=sum(bool(n and m and (n,m) in normpairs) for n,m in zip(rec.cert,rec.model)))
    write_json("source_profile.json",profile)
    unique=c[~c.cert.duplicated(False)&c.ne("").all(axis=1)]
    clean=unique[~unique.cert.isin(set(rec.cert)|{v for _,v in candidates})&~unique.model.isin(rec.model)]
    healthy=clean[clean.status=="적합"].sample(1000,random_state=42)
    sample=healthy[:950].copy()
    extra=clean[clean.status.isin(["기간만료","안전인증취소"])].sample(20,random_state=42)
    multi=c[c.cert.duplicated(False)&c.ne("").all(axis=1)&~c.cert.isin(rec.cert)&~c.model.isin(rec.model)].drop_duplicates("cert").sample(20,random_state=42)
    exact=set(zip(rec.cert,rec.model))
    recall=unique[unique.status.eq("적합") & pd.Series([(n,m) in exact for n,m in zip(unique.cert,unique.model)],index=unique.index)].head(10)
    shortage=10-len(recall)
    sample=pd.concat([sample,extra,multi,recall,healthy.iloc[950:950+shortage]]).reset_index(drop=True)
    labels=[set() for _ in range(len(sample))]
    for i in range(600,950):
        issue=["missing","unknown","model","maker","category","duplicate","multi_error"][i%7]
        if issue=="missing": sample.loc[i,"cert"]="";labels[i].add("missing")
        elif issue=="unknown": sample.loc[i,"cert"]=f"AXTEST-{i}";labels[i].add(issue)
        elif issue=="duplicate":
            sample.loc[i]=sample.loc[i-1];labels[i].update(labels[i-1] | {"duplicate"});labels[i-1].add("duplicate")
        elif issue=="multi_error":
            sample.loc[i,["maker","model"]]=["모의 제조사","모의 모델"];labels[i].update(["maker","model"])
        else: sample.loc[i,issue]="모의 입력 오류";labels[i].add(issue)
    for i in range(950,970): labels[i].add("inactive")
    for i in range(970,990): labels[i].add("multiple")
    for i in range(990,990+len(recall)): labels[i].add("recall")
    sample["sku"]=[f"AX-{i:04d}" for i in range(len(sample))]
    sample=sample[FIELDS];sample.to_csv(ROOT/"data/sample/requests.csv",index=False)
    pd.DataFrame({"sku":sample.sku,"issues":["|".join(sorted(x)) for x in labels]}).to_csv(ROOT/"data/sample/truth.csv",index=False)
    submit(db,sample);db.close();os.link(handle.name,DB);os.unlink(handle.name)
    print("적재 완료",len(a),len(b),len(sample),profile["recall_pair_matching"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("folder");build(p.parse_args().folder)

