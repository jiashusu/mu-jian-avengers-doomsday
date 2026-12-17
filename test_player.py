from playwright.sync_api import sync_playwright
from pathlib import Path
import sys
root=Path(__file__).resolve().parent
(root/"output/playwright").mkdir(parents=True,exist_ok=True)
def test(engine):
    browser=engine.launch()
    page=browser.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,offline=False)
    errors=[]
    page.on('console',lambda m:print(m.text))
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.set_default_timeout(3000)
    page.goto((root/'player/index.html').as_uri())
    page.route("http**",lambda route:route.abort())
    def check(condition):
        assert page.evaluate(condition),condition
    def tap(id):page.locator('#'+id).tap()
    def upload(raw):
        page.locator('#pick').set_input_files(dict(name='test.srt',mimeType='text/plain',buffer=raw.encode()))
        page.wait_for_timeout(120)
    upload('bad')
    print(errors,page.locator("#name").text_content())
    check("!cues.length&&$('name').textContent.includes('无法')")
    upload('\ufeff1\r\n00:00:00,000 --> 00:00:01,200\r\n第一句\r\n第二行\r\n\r\n2\r\n00:00:03.000 --> 00:02:00.000\r\n下一句')
    check("cues.length===2&&$('line').textContent==='第一句\\n第二行'")
    page.context.set_offline(True)
    tap('play');page.wait_for_timeout(330);tap('play')
    check('!running&&base>.3&&base<1.2')
    page.wait_for_timeout(150);check('now()===base')
    page.locator('#jump').fill('000030');tap('go')
    check("base===30&&$('line').textContent==='下一句'")
    for index,n in enumerate([-10,-5,-1,1,5,10]):
        before=page.evaluate('now()')
        page.locator('#steps button').nth(index).tap()
        check(f'base==={before+n}')
    page.locator('#seek').evaluate("e=>{e.value=2;e.dispatchEvent(new Event('input'))}")
    check("base===2&&!$('line').textContent")
    tap('gear')
    page.select_option('#color','#ff7868')
    for id,value in [('size',36),('light',19),('pos',75)]:
        page.locator('#'+id).evaluate(f"e=>{{e.value={value};e.dispatchEvent(new Event('input'))}}")
    tap('done')
    tap('play');page.wait_for_timeout(1200)
    check("running&&$('line').textContent==='下一句'&&$('line').style.opacity==='0.19'")
    page.wait_for_timeout(3200)
    check("document.body.classList.contains('clean')&&!document.querySelector('video,audio')")
    page.touchscreen.tap(170,300);tap('play')
    page.context.set_offline(False);page.reload();page.context.set_offline(True)
    check("base>=6&&$('size').value==='36'&&$('color').value==='#ff7868'")
    page.set_viewport_size({'width':844,'height':390})
    check("document.body.scrollWidth<=innerWidth&&$('play').getBoundingClientRect().bottom<=innerHeight")
    page.evaluate('seek(119.9)');tap('play');page.wait_for_timeout(250)
    check('!running&&base===120')
    tap('play');check('running&&now()<1')
    page.context.set_offline(False);page.goto((root/'幕间.html').as_uri());page.context.set_offline(True)
    check('cues.length>100')
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path=f'output/playwright/{engine.name}.png')
    assert not errors,errors
    print(engine.name,'offline PASS',page.evaluate('cues.length'))
    browser.close()
with sync_playwright() as p:
    for engine in (p.webkit,p.chromium):test(engine)
