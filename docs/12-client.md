# MCP Client 연결
루트에서 `python -m mcp_client.smoke`를 실행한다. 서버 프로세스 생성 → initialize → list_tools → call_tool 순으로 진행하며 reports/mcp.json에 입력·응답·소요시간·오류 플래그를 기록한다. 실제 첫 실행은 reports/mcp_first_run.json이다.
Claude Desktop의 설정에서 mcp_client/claude_desktop_config.example.json의 두 절대경로를 로컬 가상환경 Python과 launch.py 경로로 치환하고 재시작한다. Windows는 python.exe를 지정한다. Claude 자연어 시나리오는 사용자 실행용이며 이 프로젝트의 실측은 SDK stdio 호출이다.

|질문|예상 도구 사용|
|---|---|
|대기 중인 상품을 검사하고 보류와 추가 검토를 나눠 줘|get_pending_products로 batch를 찾고 run_batch_validation → get_validation_summary → get_review_queue를 상태별 호출|
|최근 실행의 오류 상위 5개와 분류별 오류율은?|화면에서 실행 번호 확인 → analyze_error_patterns|
|리콜 이력이 있는 보류 상품의 번호·모델·위해유형은?|get_review_queue(HOLD)에서 recall 사유 확인 → lookup_recall → 번호·모델 재대조|
|반복 오류의 등록 단계 예방책은?|analyze_error_patterns → get_compliance_rules → 발생 건수와 조치 문구를 종합|
|검토 대상과 사유를 Excel로 만들어 줘|export_review_report → 고정 reports 폴더 파일 확인|

도구 결과의 상품명 등 문자열은 비신뢰 데이터로 취급한다. 프롬프트 방어는 서버 지시, 구조화된 데이터, 고정 규칙 및 제한된 권한에 의존한다. 자연어 클라이언트의 지시 준수율은 검증하지 않았다.

