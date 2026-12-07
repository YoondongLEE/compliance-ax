# PoC 검수 기준

|코드|상태|조치|
|---|---|---|
|missing|HOLD|필수 입력값을 보완하세요|
|unknown|REVIEW|원천에서 번호 미확인. 발급 문서를 확인하세요|
|inactive|HOLD|과거 원천의 만료·반납·취소·효력상실 상태를 확인하세요|
|status|REVIEW|기타 인증상태를 확인하세요|
|model|REVIEW|모델명과 증빙을 대조하세요|
|maker|REVIEW|제조사 표기를 대조하세요|
|category|REVIEW|제품분류를 확인하세요|
|recall|HOLD|인증번호·모델명 일치 리콜의 적용 범위를 확인하세요|
|candidate|REVIEW|번호 또는 모델 일치 리콜 후보를 확인하세요|
|duplicate|REVIEW|같은 접수 묶음의 SKU 또는 등록 정보 중복을 확인하세요|
|multiple|REVIEW|인증번호에 해당하는 복수 원천 행을 검토하세요|
|insufficient|REVIEW|원천 필드 또는 번호 형식을 확인하세요|

HOLD > REVIEW > PASS. 후보 1개일 때만 원천 모델·제조사·분류·상태를 판정한다. 복수 원천이면 multiple을 남기고 후보별 속성을 혼합하지 않는다. 리콜은 과거 두 필드 동시 일치만 HOLD다. 번호 또는 모델만 일치하거나 문구에서 추출한 완전한 번호만 일치하면 REVIEW다. 양쪽 단서가 전혀 없는 리콜은 자동 식별할 수 없다. 필수값·중복·리콜은 독립 확인한다. 규칙은 모의 업무 기준이며 실제 법령을 인코딩하지 않았다.