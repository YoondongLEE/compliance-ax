# 데이터 명세
```mermaid
erDiagram
  raw_certifications ||--|| kc_certifications : source_row
  raw_recalls ||--|| product_recalls : source_row
  product_recalls ||--o{ recall_tokens : contains
  batches ||--|{ product_requests : contains
  batches ||--o| validation_runs : executes
  validation_runs ||--|{ validation_results : records
  product_requests ||--o| validation_results : receives
  validation_results ||--o{ validation_issues : flags
  validation_rules ||--o{ validation_issues : defines
```
원천과 정규화 테이블은 파일 내 1부터 시작하는 행 번호로 대응한다. 이 두 원천 관계는 적재 시 맞추는 논리 참조다. 나머지 FK와 UNIQUE 제약은 sql/schema.sql에 기재했다. 감사 테이블은 업무 호출·성공·오류 유형·시각·응답 시간을 독립 보관한다.
인증번호 중복은 삭제하지 않는다. 번호 인덱스는 후보를 찾고 행 ID가 원본을 식별한다. 리콜은 번호와 모델 인덱스를 별도로 사용한다. 접수 해시는 열 순서를 고정한 행 목록을 SHA-256 처리한다. 행 순서가 달라지면 다른 접수다. 중복 상품 검사는 같은 접수 묶음 범위다.
실행 때 BEGIN IMMEDIATE로 동시 쓰기를 직렬화하고 전체 결과를 한 트랜잭션에 기록한다. 실패하면 실행·상품 결과·사유를 함께 롤백한다. 같은 묶음의 재호출은 기존 실행 ID를 반환한다. 실제 스냅샷 교체는 신규 DB 구축 후 전환한다. 운영 중 원천 증분 갱신은 범위 밖이다.

