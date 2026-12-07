"""Optional UI verification. Install playwright and a local Chromium first."""
from pathlib import Path
import os,subprocess,sys,time,urllib.request
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
url="http://127.0.0.1:8502"
proc=subprocess.Popen([sys.executable,"-m","streamlit","run","app.py","--server.port","8502","--server.address","127.0.0.1","--server.headless","true"],cwd=root)
try:
    for _ in range(100):
        try: urllib.request.urlopen(url+"/_stcore/health",timeout=.5).read();break
        except OSError: time.sleep(.1)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv("AX_CHROME"),args=["--no-sandbox","--disable-gpu"])
        page=browser.new_page(viewport={"width":1440,"height":960})
        page.goto(url)
        for label,ready,name in [("검수 현황","오류 유형별 발생 건수","overview"),("상품 등록 및 검수","상품 요청 파일","upload"),("검수 결과 조회","상세 조회 · 요청 ID","results"),("운영 데이터 분석","제품분류별 오류율 (%)","analysis"),("실행 이력","검수 결과 Excel","history")]:
            page.locator('[data-testid="stSidebar"]').get_by_text(label,exact=True).click()
            page.get_by_text(ready,exact=True).first.wait_for(timeout=20000)
            page.wait_for_timeout(800)
            assert not page.locator('[data-testid="stException"]').count()
            page.screenshot(path=root/f"screenshots/{name}.png")
        browser.close();print("브라우저 화면 5개 확인")
finally:proc.terminate();proc.wait()

