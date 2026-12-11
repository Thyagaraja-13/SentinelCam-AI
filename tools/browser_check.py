"""Optional Playwright acceptance test. Run from a development environment."""
import sys,threading,secrets,os
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'src'))
from sentinelcam.server import ConsoleServer
passwords={r:secrets.token_urlsafe(16) for r in ('analyst','viewer')}
with ConsoleServer(root/'demonstrations/medical-delivery/run',0,passwords) as server:
    worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('SENTINEL_CHROMIUM') or None)
            page=browser.new_page(viewport={'width':1260,'height':960},device_scale_factor=1)
            errors=[];page.on('pageerror',lambda exc:errors.append(str(exc)))
            page.goto(f'http://127.0.0.1:{server.server_port}')
            page.select_option('#role','analyst');page.fill('#code',passwords['analyst'])
            page.click('button.primary');page.wait_for_selector('#workspace')
            def seek(t):
                page.locator('#seek').evaluate('(s,n)=>{s.value=n;s.dispatchEvent(new Event("input"))}',t*4)
            seek(14);page.wait_for_timeout(160)
            assert page.inner_text('#area')=='Blocked'
            if os.environ.get('SENTINEL_SCREENSHOT'):
                page.screenshot(path=os.environ['SENTINEL_SCREENSHOT'],full_page=True)
            seek(30);assert page.inner_text('#area')=='Unknown'
            seek(42);assert page.inner_text('#tele')=='Stale'
            page.select_option('#filter','security');assert page.locator('#events tr').count()==1
            page.locator('#events button').click();assert page.inner_text('#clock')=='24.00 s'
            page.select_option('#signal','east');page.click('#play');page.wait_for_timeout(850);page.click('#play')
            assert page.inner_text('#clock')!='24.00 s'
            page.click('#theme');assert page.locator('html.light').count()==1
            page.set_viewport_size({'width':390,'height':844})
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert page.locator('#exports').is_visible()
            with page.expect_download() as dl:
                page.locator('a[href="/incidents.csv"]').click()
            assert dl.value.suggested_filename=='incidents.csv'
            page.click('#logout');page.wait_for_selector('#login')
            assert not errors,errors
            browser.close()
            print('Chromium browser passed login, rendered camera, stale states, event seek/filter, playback, chart, theme, mobile width, download and logout.')
    finally:
        server.shutdown();worker.join()
