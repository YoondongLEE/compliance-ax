from pathlib import Path
from collections import Counter
from contextlib import closing
import hashlib, io, json, os, re, sqlite3, time, unicodedata, zipfile
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = Path(os.environ.get("AX_DB", ROOT / "data/ax.db"))
FIELDS = ["sku","cert","model","maker","category","name"]
RULES = {
 "missing": ("HOLD","필수 입력값을 보완하세요"),
 "unknown": ("REVIEW","원천에서 번호 미확인. 발급 문서를 확인하세요"),
 "inactive": ("HOLD","과거 원천의 만료·반납·취소·효력상실 상태를 확인하세요"),
 "status": ("REVIEW","기타 인증상태를 확인하세요"),
 "model": ("REVIEW","모델명과 증빙을 대조하세요"),
 "maker": ("REVIEW","제조사 표기를 대조하세요"),
 "category": ("REVIEW","제품분류를 확인하세요"),
 "recall": ("HOLD","인증번호·모델명 일치 리콜의 적용 범위를 확인하세요"),
 "candidate": ("REVIEW","번호 또는 모델 일치 리콜 후보를 확인하세요"),
 "duplicate": ("REVIEW","같은 접수 묶음의 SKU 또는 등록 정보 중복을 확인하세요"),
 "multiple": ("REVIEW","인증번호에 해당하는 복수 원천 행을 검토하세요"),
 "insufficient": ("REVIEW","원천 필드 또는 번호 형식을 확인하세요")}
def norm(s):
    return unicodedata.normalize("NFC",str(s)).strip().upper()
TOKEN = re.compile(r"[A-Z]{1,3}[0-9][A-Z0-9]{3,10}-[0-9]{3,6}")
def tokens(s):
    return TOKEN.findall(norm(s).split("(인증모델")[0])
def key(s):
    v=norm(s)
    return v if len(tokens(v))<2 and re.fullmatch(r"[A-Z0-9]+(?:-[A-Z0-9]+)+",v) and any(c.isdigit() for c in v) else ""
def connect():
    db=sqlite3.connect(DB,timeout=30)
    db.row_factory=sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    return db
def rows(db,sql,args=()):
    return [dict(r) for r in db.execute(sql,args)]
def parse_upload(data,name):
    if not 0<len(data)<=5_000_000: raise ValueError("파일 크기는 1바이트~5MB입니다")
    ext=Path(name).suffix.lower()
    if ext==".csv":
        df=pd.read_csv(io.BytesIO(data),dtype=str,keep_default_na=False,nrows=5001)
    elif ext==".xlsx":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist())>25_000_000: raise ValueError("압축 해제 크기 초과")
        df=pd.read_excel(io.BytesIO(data),dtype=str,keep_default_na=False,nrows=5001)
    else: raise ValueError("CSV 또는 XLSX를 사용하세요")
    if set(df.columns)!=set(FIELDS) or not 1<=len(df)<=5000: raise ValueError("열 이름 또는 행 수(1~5000)를 확인하세요")
    if df.map(lambda s:len(s)>1000 or "\x00" in s).any().any(): raise ValueError("입력 길이 또는 문자 오류")
    return df[FIELDS]
def submit(db,df):
    items=list(df[FIELDS].itertuples(index=False,name=None))
    batch=hashlib.sha256(json.dumps(items,ensure_ascii=False).encode()).hexdigest()
    with db:
        if db.execute("insert or ignore into batches values(?)",(batch,)).rowcount:
            db.executemany("insert into product_requests(batch,sku,cert,model,maker,category,name) values(?,?,?,?,?,?,?)",[(batch,*p) for p in items])
    return batch
def duplicates(items):
    return Counter(norm(p["sku"]) for p in items),Counter(tuple(norm(p[k]) for k in FIELDS[1:5]) for p in items)
def evaluate(db,p,counts):
    flags=set()
    cert,model=key(p["cert"]),norm(p["model"])
    if any(not norm(p[k]) for k in FIELDS): flags.add("missing")
    if counts[0][norm(p["sku"])]>1 or counts[1][tuple(norm(p[k]) for k in FIELDS[1:5])]>1: flags.add("duplicate")
    matches=rows(db,"select * from kc_certifications where cert=? and cert<>''",(cert,))
    if p["cert"].strip() and not cert: flags.add("insufficient")
    elif cert and not matches: flags.add("unknown")
    if len(matches)>1: flags.add("multiple")
    if len(matches)==1:
        c=matches[0]
        status=c["status"].replace(" ","")
        if status in ("기간만료","반납","안전인증취소") or "효력상실" in status: flags.add("inactive")
        elif status!="적합": flags.add("status" if status else "insufficient")
        for k in ("model","maker","category"):
            if not c[k]: flags.add("insufficient")
            elif norm(p[k]) and norm(p[k])!=c[k]: flags.add(k)
    recalls=rows(db,"select * from product_recalls where (cert=? and cert<>'') or (model=? and model<>'')",(cert,model))
    if any(cert and model and r["cert"]==cert and r["model"]==model for r in recalls): flags.add("recall")
    elif recalls or (cert and db.execute("select 1 from recall_tokens where cert=? limit 1",(cert,)).fetchone()): flags.add("candidate")
    state="HOLD" if any(RULES[f][0]=="HOLD" for f in flags) else "REVIEW" if flags else "PASS"
    return state,sorted(flags)
def run(db,batch):
    started=time.perf_counter()
    try:
        return _run(db,batch)
    except Exception as exc:
        db.rollback()
        try: audit(db,"validation_run",False,started,type(exc).__name__)
        except sqlite3.DatabaseError: pass
        raise

def _run(db,batch):
    t=time.perf_counter()
    with db:
        db.execute("BEGIN IMMEDIATE")
        old=db.execute("select id from validation_runs where batch=?",(batch,)).fetchone()
        if old: return old[0]
        items=rows(db,"select * from product_requests where batch=? order by id",(batch,))
        if not items: raise ValueError("접수 묶음이 없습니다")
        counts=duplicates(items)
        rid=db.execute("insert into validation_runs(batch) values(?)",(batch,)).lastrowid
        for p in items:
            state,issues=evaluate(db,p,counts)
            result=db.execute("insert into validation_results(run,request,state) values(?,?,?)",(rid,p["id"],state)).lastrowid
            db.executemany("insert into validation_issues values(?,?)",[(result,i) for i in issues])
        db.execute("update validation_runs set seconds=? where id=?",(time.perf_counter()-t,rid))
    return rid
def audit(db,tool,success,start,detail):
    with db: db.execute("insert into audit_logs(tool,success,ms,detail) values(?,?,?,?)",(tool,int(success),(time.perf_counter()-start)*1000,detail[:200]))
def report(db,rid):
    data=pd.read_sql_query("""select p.*,r.state,group_concat(i.code) issues,group_concat(v.instruction) actions
      from validation_results r join product_requests p on p.id=r.request
      left join validation_issues i on i.result=r.id left join validation_rules v on v.code=i.code
      where r.run=? group by r.id order by r.id""",db,params=(rid,))
    if data.empty: raise ValueError("검수 실행 번호를 확인하세요")
    def safe(s):
        return "'"+s if isinstance(s,str) and s.lstrip().startswith(("=","+","-","@")) else s
    out=io.BytesIO()
    with pd.ExcelWriter(out,engine="openpyxl") as w:
        for label,frame in [("전체",data),("담당자 확인",data[data.state=="REVIEW"]),("보류",data[data.state=="HOLD"])]:
            frame.map(safe).to_excel(w,sheet_name=label,index=False)
            sheet=w.sheets[label];sheet.freeze_panes="C2";sheet.auto_filter.ref=sheet.dimensions
            from openpyxl.styles import Font, PatternFill
            from openpyxl.utils import get_column_letter
            for idx,column in enumerate(frame.columns,1):
                values=frame[column].fillna("").astype(str)
                width=max([len(column)+2,*[len(s)+4 for s in values]])
                sheet.column_dimensions[get_column_letter(idx)].width=min(65,max(12,width))
                cell=sheet.cell(1,idx);cell.font=Font(bold=True,color="FFFFFF")
                cell.fill=PatternFill("solid",fgColor="246257")
    return out.getvalue()

