# 데이터 준비

원본 CSV 두 개와 생성된 SQLite DB는 공개 저장소에 포함하지 않는다. `sample/`은 기존 실험의 모의 상품 요청 및 정답 레이블이며, 실제 쇼핑몰 등록 데이터가 아니다.

|원천|권장 파일명|행 수|SHA-256|
|---|---|---:|---|
|[공공데이터포털](https://www.data.go.kr/data/15040703/fileData.do)|`certifications_20220801.csv`|152,433|`9234fefb0507ae48e77777ebba474531ea3f885170092fca2dae88dd39005fbc`|
|[공공데이터포털](https://www.data.go.kr/data/15040696/fileData.do)|`recalls_20230809.csv`|881|`92e175ec8b51b24e980847e49411de9ac21c361e9cb11ac71987d6dd2f558764`|

위의 날짜와 일치하는 CP949 CSV를 `data/raw/`에 넣는다. 포털에서 최신 파일만 제공되는 경우 원래 스냅샷을 별도로 확보해야 동일한 결과를 재현할 수 있다.

프로젝트 루트에서 의존성 설치 후:

```bash
python bootstrap.py data/raw
python -m mcp_client.smoke
python -m streamlit run app.py
```

`bootstrap.py`는 DB와 샘플 및 원천 프로파일을 생성한다. 기존 DB가 있으면 중단한다. 전체 테스트 및 성능 측정은 원천 적재 이후 실행한다.
