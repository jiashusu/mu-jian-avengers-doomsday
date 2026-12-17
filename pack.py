from pathlib import Path
import json,sys
html=Path('player/index.html').read_text()
if len(sys.argv)>1:
    srt=Path(sys.argv[1])
    data=json.dumps([srt.read_text(),srt.name],ensure_ascii=False).replace('<',r'\u003c')
    html=html.replace('/*BUNDLE*/',f'loadSRT(...{data},true)')
Path('幕间.html').write_text(html)
Path('幕间.js').write_text('''// Scriptable · 幕间
const view = new WebView()
const page = '''+json.dumps(html,ensure_ascii=False)+'''
await view.loadHTML(page)
try {
  Device.isScreenKeptAwake = true
  await view.present(true)
} finally {
  Device.isScreenKeptAwake = false
}
Script.complete()
''')
