import io,sqlite3
import pytest
from src.core import *
@pytest.fixture
def db():
    d=sqlite3.connect(":memory:");d.row_factory=sqlite3.Row;d.execute("pragma foreign_keys=on")
    d.executescript((ROOT/"sql/schema.sql").read_text())
    d.executemany("insert into validation_rules values(?,?,?)",[(k,*v) for k,v in RULES.items()])
    d.execute("insert into kc_certifications values(1,'KC-123','MODEL','MAKER','CAT','NAME','적합')")
    d.commit();yield d;d.close()
def product(**kw):return dict(dict(zip(FIELDS,["S","KC-123","MODEL","MAKER","CAT","NAME"])),**kw)
@pytest.mark.parametrize("changes,expected",[({},set()),({"cert":""},{"missing"}),({"cert":"NC-999"},{"unknown"}),({"maker":"B"},{"maker"}),({"model":"A"},{"model"}),({"model":"X","maker":"Y"},{"model","maker"}),({"category":"B"},{"category"}),({"cert":"KC-123 / XY-1"},{"insufficient"})])
def test_fields(db,changes,expected):
    p=product(**changes);state,issues=evaluate(db,p,duplicates([p]))
    assert set(issues)==expected
    assert state==("PASS" if not expected else "HOLD" if "missing" in expected else "REVIEW")
@pytest.mark.parametrize("status",["기간만료","안전인증취소","반납"])
def test_inactive(db,status):
    db.execute("update kc_certifications set status=?",(status,));p=product()
    assert evaluate(db,p,duplicates([p]))==("HOLD",["inactive"])
@pytest.mark.parametrize("cert,code,state",[("KC-123","recall","HOLD"),("XX-999","candidate","REVIEW")])
def test_recall(db,cert,code,state):
    db.execute("insert into product_recalls values(1,?,'MODEL','테스트')",(cert,))
    p=product();assert evaluate(db,p,duplicates([p]))==(state,[code])
def test_multiple(db):
    db.execute("insert into kc_certifications select 2,cert,model,maker,category,name,status from kc_certifications")
    p=product();assert evaluate(db,p,duplicates([p]))==("REVIEW",["multiple"])
def test_duplicate_retry(db):
    df=pd.DataFrame([product(),product()]);b=submit(db,df);assert b==submit(db,df)
    assert run(db,b)==run(db,b);assert db.execute("select count(*) from validation_issues where code='duplicate'").fetchone()[0]==2
def test_rollback(db):
    b=submit(db,pd.DataFrame([product()]))
    db.execute("create trigger fail before insert on validation_results begin select raise(abort,'disk error'); end")
    with pytest.raises(sqlite3.DatabaseError):run(db,b)
    assert not rows(db,"select * from validation_runs")
@pytest.mark.parametrize("data,name",[(b"","empty.csv"),(b"bad\n1","bad.csv"),(b"abc","bad.exe"),(b"abc","bad.xlsx")])
def test_upload(data,name):
    with pytest.raises((ValueError,zipfile.BadZipFile)):parse_upload(data,name)
def test_wire():
    import asyncio
    from mcp_client.smoke import main
    asyncio.run(main())
def test_real_source():
    with closing(connect()) as d:
        assert d.execute("select count(*) from product_recalls where cert=''").fetchone()[0]>0
        assert d.execute("select count(*) from (select cert from kc_certifications where cert<>'' group by cert having count(*)>1)").fetchone()[0]>0


def test_candidate_token(db):
    db.execute("insert into product_recalls values(1,'','ALT','테스트')")
    db.execute("insert into recall_tokens values(1,'KC-123')")
    p=product();assert evaluate(db,p,duplicates([p]))==("REVIEW",["candidate"])

def test_unknown_status(db):
    db.execute("update kc_certifications set status='청문실시'")
    p=product();assert evaluate(db,p,duplicates([p]))==("REVIEW",["status"])

def test_sheet_text(db):
    b=submit(db,pd.DataFrame([product(name="=1+1")]))
    from openpyxl import load_workbook
    ws=load_workbook(io.BytesIO(report(db,run(db,b))))["전체"]
    values=[c for c in ws[2] if c.value=="'=1+1"]
    assert len(values)==1 and values[0].data_type=="s"

def test_real_multiple_number():
    with closing(connect()) as d:
        raw=d.execute("select 인증번호 from raw_recalls where 인증번호 like '%ZU10263-15001/ZU10263-15001A%'").fetchone()[0]
        assert key(raw)=="" and len(tokens(raw))>=2
