from contextlib import closing
import pandas as pd
import plotly.express as px
import streamlit as st
from src.core import DB,ROOT,FIELDS,connect,rows,parse_upload,submit,run,report,key,norm
st.set_page_config(page_title="Compliance AX",layout="wide")
st.sidebar.title("Compliance AX")
page=st.sidebar.radio("운영 메뉴",["검수 현황","상품 등록 및 검수","검수 결과 조회","운영 데이터 분석","실행 이력"])
st.sidebar.caption("국가기술표준원 과거 스냅샷 · 모의 운영")
st.title(page)
st.caption("PASS는 PoC 규칙 충족을 의미합니다. 현재 인증 유효성 및 판매 가능 여부는 별도 확인이 필요합니다.")
if not DB.exists(): st.info("README의 bootstrap 명령으로 원천을 먼저 적재하세요.");st.stop()
with closing(connect()) as db:
    def frame(sql,*params): return pd.read_sql_query(sql,db,params=params)
    runs=frame("select * from validation_runs order by id desc")
    rid=st.sidebar.selectbox("조회 실행 번호",runs.id.tolist()) if len(runs) else 0
    if page=="상품 등록 및 검수":
        st.write("UTF-8 CSV · XLSX / 최대 5 MB, 5,000행")
        st.code(", ".join(FIELDS))
        f=st.file_uploader("상품 요청 파일",type=["csv","xlsx"])
        if f:
            try:
                d=parse_upload(f.getvalue(),f.name);st.dataframe(d.head(30))
                if st.button("접수 저장"): st.success("접수 번호 "+submit(db,d))
            except Exception as e: st.error(str(e))
        pending=frame("select b.id from batches b left join validation_runs r on r.batch=b.id where r.id is null")
        if len(pending):
            b=st.selectbox("대기 중인 접수 묶음",pending.id)
            if st.button("일괄 검수"):
                try:
                    with st.spinner("인증·리콜 대조 중"): run(db,b)
                    st.rerun()
                except Exception as exc: st.error(f"검수 중단 · {type(exc).__name__}")
        else: st.info("현재 대기 중인 묶음이 없습니다.")
    elif page=="실행 이력":
        st.dataframe(runs,hide_index=True);st.subheader("도구 호출 기록");st.dataframe(frame("select * from audit_logs order by id desc limit 500"),hide_index=True)
        if rid: st.download_button("검수 결과 Excel",report(db,rid),f"review-{rid}.xlsx")
    elif not rid: st.info("상품 등록 및 검수에서 첫 검수를 실행하세요.")
    else:
        d=frame("""select p.*,r.state,coalesce(group_concat(i.code),'') issues from validation_results r join product_requests p on p.id=r.request left join validation_issues i on i.result=r.id where r.run=? group by r.id""",rid)
        categories=frame((ROOT/"sql/categories.sql").read_text(),rid)
        patterns=frame("select code,count(*) n from validation_issues i join validation_results r on r.id=i.result where r.run=? group by code order by n desc",rid)
        if page=="검수 현황":
            pending=db.execute("select count(*) from product_requests where id not in(select request from validation_results)").fetchone()[0]
            total=db.execute("select count(*) from product_requests").fetchone()[0]
            cols=st.columns(3)
            for col,k,v in zip(cols,["누적 요청","누적 완료","대기"],[total,total-pending,pending]):col.metric(k,f"{v:,}")
            st.divider()
            cols=st.columns(4)
            for col,k in zip(cols,["PASS","REVIEW","HOLD"]):col.metric(k,int(d.state.eq(k).sum()))
            cols[3].metric("이번 실행",f"{runs.loc[runs.id==rid,'seconds'].iloc[0]:.3f}초")
            left,right=st.columns(2)
            left.subheader("오류 유형별 발생 건수")
            left.plotly_chart(px.bar(patterns.sort_values("n"),x="n",y="code",orientation="h",color_discrete_sequence=["#246257"],labels={"n":"건수","code":"검수 규칙"}),width="stretch")
            right.subheader("제품분류별 검수 결과");right.table(categories.head(7).rename(columns={"category":"제품분류","total":"표본","flagged":"오류","flagged_pct":"오류율 %"}))
        elif page=="검수 결과 조회":
            q=st.text_input("상품명 또는 인증번호 검색")
            if q: d=d[d.name.str.contains(q,regex=False,case=False)|d.cert.str.contains(q,regex=False,case=False)]
            for col,k,title in zip(st.columns(3),["category","state","issues"],["제품분류","검수상태","오류 유형"]):
                options=sorted(set(",".join(d[k]).split(","))-{""}) if k=="issues" else sorted(set(d[k]))
                selected=col.selectbox(title,["전체"]+options)
                if selected!="전체": d=d[d[k].map(lambda v:selected in v.split(","))] if k=="issues" else d[d[k]==selected]
            st.dataframe(d.drop(columns="batch"),hide_index=True)
            if len(d):
                pid=st.selectbox("상세 조회 · 요청 ID",d.id);p=d[d.id==pid].iloc[0]
                st.subheader("등록 정보");st.dataframe(d[d.id==pid][FIELDS])
                st.subheader("인증제품 원문");st.dataframe(frame("select a.* from kc_certifications c join raw_certifications a on a.source_row=c.id where c.cert=? and c.cert<>''",key(p.cert)))
                st.subheader("리콜 후보 원문");st.dataframe(frame("select a.* from product_recalls c join raw_recalls a on a.source_row=c.id where (c.cert=? and c.cert<>'') or (c.model=? and c.model<>'') or c.id in (select recall_id from recall_tokens where cert=?)",key(p.cert),norm(p.model),key(p.cert)))
                for code in p.issues.split(","):
                    if code:st.write(db.execute("select instruction from validation_rules where code=?",(code,)).fetchone()[0])
        else:
            for title,table in [("오류 유형",patterns),("제품분류별 오류율 (%)",categories),("제조사별 오류율 (%)",d.assign(flag=d.state.ne("PASS").astype(int)*100).groupby("maker").flag.agg(["size","mean"]).sort_values("size",ascending=False)),("공공 원천 인증상태",frame("select status,count(*) n from kc_certifications group by status order by n desc")),("공공 원천 리콜 위해유형",frame("select hazard,count(*) n from product_recalls group by hazard order by n desc"))]:
                st.subheader(title);st.dataframe(table)
            st.write("등록 단계에서 필수값과 묶음 내 중복을 먼저 검사하고, 모델·제조사 표기 차이는 증빙과 함께 검토하세요.")

