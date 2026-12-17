from playwright.sync_api import sync_playwright
from pathlib import Path
import zipfile,openpyxl,os
with sync_playwright() as s:
 b=s.chromium.launch(executable_path=os.environ.get('CHROME','chromium'),args=['--no-sandbox'])
 errors=[]
 def new(w,h):
  p=b.new_page(viewport=dict(width=w,height=h))
  p.set_default_timeout(12000)
  p.on('pageerror',lambda e:errors.append(str(e)))
  if os.getenv('OFFLINE'):
   p.context.set_offline(True)
   p.goto(Path('TaxGuard-Demo.html').resolve().as_uri())
  else:p.goto('http://127.0.0.1:8040/dist/')
  p.wait_for_selector('.entry')
  return p
 def shot(p,n):
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),n
  p.screenshot(path='docs/screens/'+n+'.png')
 def tab(n):
  p.get_by_role('button',name=n,exact=True).first.click()
 def ready():
  p.wait_for_selector('#xlsx:enabled')
 p=new(1440,960)
 p.keyboard.press('Tab')
 assert p.locator('.skip').evaluate('el=>el===document.activeElement')
 p.keyboard.press('Tab')
 p.locator('.wordmark').blur()
 shot(p,'desktop')
 p.click('#allCases')
 assert p.locator('#samples .case').count()==27
 p.click('#launch');ready()
 shot(p,'intake')
 wage=p.get_by_label('Wages',exact=True)
 wage.fill('-2');wage.blur()
 assert p.is_disabled('#xlsx')
 wage.fill('60010');wage.blur();ready()
 print('wage corrected')
 for kind in ['xlsx','zip']:
  with p.expect_download() as d:p.click('#'+kind)
  f=d.value.path()
  z=zipfile.ZipFile(f)
  assert z.testzip()==None
  if kind=='xlsx':
   book=openpyxl.load_workbook(f.open('rb'))
   assert not book._external_links
   assert any(str(c.value).startswith('60010') for sheet in book for row in sheet for c in row)
   print(book.sheetnames)
  else:assert 'workpapers.xlsx' in z.namelist()
 tab('Review findings');p.fill('#notes','demo only')
 p.reload();ready()
 assert p.input_value('#notes')=='demo only'
 other=new(390,844);shot(other,'mobile')
 other.click('#traceHome');other.wait_for_selector('.trace strong');shot(other,'phone')
 assert '$60,000.00' in other.inner_text('.trace')
 other.close()
 tab('Documents & intake')
 assert wage.input_value()=='60010'
 p.once('dialog',lambda d:d.accept());p.click('#reset');tab('Documents & intake')
 assert float(wage.input_value())==60000
 print('persistence, isolation, reset')
 p.click('.wordmark');p.locator('#samples .case').nth(1).click();ready()
 p.wait_for_selector('.chart');shot(p,'bridge')
 p.locator('#view .text-button').first.click()
 assert 'Rule' in p.inner_text('.trace')
 for w in [768,390,320]:
  p.set_viewport_size(dict(width=w,height=880));shot(p,'bridge'+str(w))
 p.set_viewport_size(dict(width=1360,height=900))
 tab('AuditGuard');tab('Load the integrated company')
 p.wait_for_selector('#confirm')
 assert not p.is_checked('#confirm')
 p.check('#confirm');tab('Run integration');ready()
 p.wait_for_selector('#view h2:has-text("Confirmed adjusted trial balance")');shot(p,'audit')
 print('audit')
 p.select_option('#caseSelect','FIC-V3-01');p.wait_for_selector('#run:enabled')
 tab('Documents & intake')
 for fmt in ['txt','csv','xlsx','json','pdf']:
  p.select_option('#fmt',fmt);p.click('#run');ready()
  assert '60,000' in p.inner_text('#extracted-preview')
 tab('Scenario comparison');tab('Run comparison');p.wait_for_selector('#comparison')
 tab('Workpapers');tab('Client requests')
 print('formats, comparison, workpapers, requests',errors)
 assert not errors
 p.select_option('#caseSelect','FIC-V3-19')
 p.wait_for_selector('#run:enabled');p.click('#run');ready();tab('Review findings')
 tab('Acknowledge');assert p.get_by_text('Acknowledged',exact=True).is_disabled()
 tab('Client requests');assert 'W-2' in p.inner_text('#view')
 print('missing case and acknowledgment passed')
