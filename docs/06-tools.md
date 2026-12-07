# MCP 도구 사전

|도구|입출력|업무|
|---|---|---|
|get_pending_products|`(limit_rows: int = 20) -> list[dict]`|미검수 요청의 행 번호와 접수 묶음을 최대 100건 조회합니다.|
|lookup_certification|`(cert: str) -> list[dict]`|인증번호의 원천 행 후보를 최대 100건 반환합니다.|
|lookup_recall|`(cert: str, model: str = '') -> list[dict]`|번호 또는 모델이 일치하는 과거 리콜 후보와 위해유형을 반환합니다.|
|get_compliance_rules|`() -> list[dict]`|고정된 PoC 검수 규칙과 조치 안내를 읽습니다.|
|validate_product|`(request_id: int) -> dict`|단일 요청을 접수 묶음 내 중복까지 포함하여 미리 검수합니다.|
|run_batch_validation|`(batch: str) -> dict`|접수 묶음을 원자적으로 일괄 검수하고 실행 번호를 반환합니다.|
|get_validation_summary|`(run_id: int) -> list[dict]`|지정한 실행의 상태별 상품 수를 집계합니다.|
|analyze_error_patterns|`(run_id: int) -> dict`|빈도 상위 5개 오류와 오류율 순 상위 100개 분류를 반환합니다.|
|get_review_queue|`(run_id: int, state: str = 'REVIEW', limit_rows: int = 20) -> list[dict]`|검토 또는 보류 상품과 사유를 조회합니다.|
|export_review_report|`(run_id: int) -> dict`|고정 보고서 폴더에 검수 결과와 예외 큐 XLSX를 생성합니다.|

run_batch_validation은 결과를 쓰고 export_review_report는 고정 파일명을 사용한다. validate_product는 저장 전 미리보기다. 다른 도구는 읽기 동작이며 감사 로그만 남긴다. SQL 값은 바인딩한다. 상세 목록 기본 20, 최대 100건. 상위 오류는 5개, 분류 집계는 최대 100개. 입력·반환값 예시는 reports/mcp_first_run.json 참조. 함수 진입 전 SDK 스키마 단계에서 거부되는 인자는 서버 업무 감사 로그 범위 밖이다.