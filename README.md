# Compliance AX
상품 등록 요청을 과거 인증·리콜 스냅샷과 대조하는 로컬 운영 도구. 1,000건의 모의 요청을 검수하고 상품별 근거와 수정 항목을 Excel로 내보낸다. 쿠팡 내부 시스템·정책·실제 상품을 사용하지 않았다. 현재 인증 유효성이나 법적 판매 가능 여부를 결정하지 않는다.

## 주요 화면 (Output)

### 1. 검수 현황
모의 상품 등록 요청 1,000건의 검수 결과(PASS 599건, REVIEW 321건, HOLD 80건)와 오류 유형별 발생 건수, 제품분류별 검수 결과를 확인한다. 화면에 표시된 해당 검수 실행 시간은 0.068초다.

![검수 현황](screenshots/overview.png)

### 2. 상품 등록 및 검수
CSV·XLSX 형식의 상품 등록 요청 파일을 업로드하여 일괄 검수한다. 파일당 최대 5MB, 5,000행으로 제한한다.

![상품 등록 및 검수](screenshots/upload.png)

### 3. 검수 결과 조회
상품명·인증번호 검색과 제품분류·검수상태·오류 유형 필터를 통해 상품별 검수 결과를 조회한다.

![검수 결과 조회](screenshots/results.png)

### 4. 운영 데이터 분석
오류 유형별 발생 빈도와 제품분류별 오류율을 집계하여 반복 오류를 파악한다. 오류율은 모의 요청 데이터에 대한 결과이며 실제 시장의 불량률이나 규제 위반율을 의미하지 않는다.

![운영 데이터 분석](screenshots/analysis.png)

### 5. 실행 이력 및 MCP 도구 호출 기록
검수 실행 이력, MCP 도구별 호출 성공 여부, 처리 시간 및 오류 정보를 조회하고 검수 결과를 Excel로 내려받는다.

![실행 이력 및 MCP 도구 호출 기록](screenshots/history.png)

> 위 화면은 과거 공공데이터와 모의 상품 등록 요청을 사용한 PoC 실행 결과다. PASS는 프로젝트 검수 규칙 충족을 의미하며 현재 법적 판매 가능 여부를 보장하지 않는다.

## 빠른 실행
Python 3.12, 터미널에서 프로젝트 루트로 이동한다. 공개 저장소에는 원본 CSV 및 생성 DB를 포함하지 않는다. 아래 원천 안내에 따라 원본 파일 두 개를 `data/raw/`에 저장한 뒤 실행한다.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python bootstrap.py data/raw
python -m mcp_client.smoke
python -m streamlit run app.py
```
브라우저에서 http://localhost:8501 을 연다. Windows PowerShell에서는 `.venv\Scripts\Activate.ps1`로 활성화한다.
기존 DB가 있으면 적재를 중단한다. 새 스냅샷을 시험할 때는 프로젝트 사본에서 새 AX_DB 경로를 지정한다. 신규 원천에 맞춘 규칙·샘플 검토 후 전환한다. seed 42와 동일 입력 해시가 재현 조건이다.

## 검증
```bash
python -m pytest -q
python measure.py
```
SDK 통합 테스트는 첫 번째 샘플 접수 묶음과 결과를 사용하며 호출 이력·보고서를 갱신한다. 원래 실행 증거는 reports/mcp_first_run.json에 보존했다. 측정은 별도 DB 복사본에서 수행한다. 전체 파일 해시, 결측 및 분포는 reports/source_profile.json, 개별 규칙별 혼동행렬과 5회 원시 시간은 reports/metrics.json을 확인한다.

## 원천과 이용 조건
산업통상부 국가기술표준원, 공공데이터포털. 두 파일데이터 카탈로그 모두 이용허락범위 제한 없음. 원본은 저장소에 포함하지 않는다. 아래 링크에서 지정된 시점의 CSV를 내려받아 `data/raw/`에 저장한다. 파일명은 `certifications_20220801.csv`, `recalls_20230809.csv`를 권장한다. 최신 파일은 기존 측정값을 재현하지 못할 수 있다. 원본 SHA-256 및 자세한 안내는 [data/README.md](data/README.md)를 참고한다.
- [인증제품 정보 20220801](https://www.data.go.kr/data/15040703/fileData.do)
- [국내리콜정보 20230809](https://www.data.go.kr/data/15040696/fileData.do)

## 구성
app.py는 운영 화면, src/core.py는 업로드·검수·보고서, sql/은 스키마와 운영 집계, mcp_server/ 및 mcp_client/는 실제 stdio 서버·클라이언트다. docs/에는 설계, 규칙, 품질, 지표, 운영 매뉴얼, 현업 평가가 있다. reports/에는 측정 결과 및 MCP 호출 기록, screenshots/에는 실화면을 담았다. 전체 검수 Excel과 별도 제출용 포트폴리오는 공개 저장소에서 제외했다.

공식 문서 · [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) · [Streamlit API](https://docs.streamlit.io/develop/api-reference)

