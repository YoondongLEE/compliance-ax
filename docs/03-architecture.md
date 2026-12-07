# 시스템 구성
```mermaid
flowchart TD
  CSV["원천 CSV 2개"] --> Load["원천 적재 및 프로파일링"]
  Load --> DB[(SQLite)]
  UI["Streamlit 업로드·조회"] --> E["Python 검수 엔진"]
  Client["SDK 또는 Claude"] -->|stdio| Server["FastMCP 허용 도구 10개"]
  Server --> E
  E --> DB
  DB --> X["상태 집계 및 Excel"]
```
원천·모의 정답·검수 경계를 분리한다. 정답 파일은 생성 및 사후 평가에서만 읽는다. MCP 인자는 정의된 업무 파라미터로 제한하며 DB 질의문과 파일 경로 입력을 받지 않는다. 자연어의 해석은 선택적 클라이언트의 역할이다. 엔진은 LLM 없이 작동한다.

