from playwright.sync_api import sync_playwright
from pathlib import Path
from threading import Thread
import time,uvicorn
from app import app

server=uvicorn.Server(uvicorn.Config(app,host='127.0.0.1',port=18769,log_level='error'))
thread=Thread(target=server.run,daemon=True)
thread.start()
for _ in range(50):
    if server.started:break
    time.sleep(.1)
assert server.started
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=p.chromium.executable_path,headless=True)
    for url,w in [(Path('web/index.html').resolve().as_uri(),390),('http://127.0.0.1:18769',1300)]:
        page=b.new_page(viewport={'width':w,'height':960})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.set_default_timeout(4500)
        page.locator('.stats').wait_for()
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
        if w>400:page.screenshot(path='models.png',full_page=True)
        page.get_by_text('盲测复盘',exact=True).click()
        page.get_by_text('新客户跟进',exact=True).first.wait_for()
        assert page.locator('tbody tr').count()==4
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
        if w>400:page.screenshot(path='preview.png',full_page=True)
        page.get_by_text('规则回归',exact=True).first.click()
        page.get_by_placeholder('搜索编号或场景').fill('内嵌凭据')
        assert page.locator('tbody tr').count()==8
        page.get_by_text('下一页').click()
        with page.expect_download() as dl:page.get_by_text('导出 JSON',exact=False).click()
        assert dl.value.suggested_filename.endswith('.json')
        if w>400:
            page.get_by_text('新建评测',exact=False).click()
            page.get_by_text('运行对比').click()
            page.locator('nav select').wait_for()
            page.locator('nav select').select_option(index=1)
            page.wait_for_function("document.querySelector('nav select').value===''")
        assert not errors,errors
        print('OK',url)
    b.close()
server.should_exit=True
thread.join(3)
