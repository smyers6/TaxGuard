"""Run local browser smoke checks with existing Chromium and Playwright."""
import subprocess,sys,time,urllib.request,tempfile,json,zipfile,os
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from openpyxl import load_workbook
base='http://127.0.0.1:8766'
server=subprocess.Popen([sys.executable,'-m','uvicorn','website.server:app','--host','127.0.0.1','--port','8766','--log-level','warning'])
shots=Path(os.environ.get('TG_SCREENSHOTS','output/web-screenshots'));shots.mkdir(parents=True,exist_ok=True)
try:
 for i in range(40):
  try:urllib.request.urlopen(base+'/api/health',timeout=1);break
  except:time.sleep(.25)
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);ctx=browser.new_context(viewport={'width':1440,'height':1000},accept_downloads=True);page=ctx.new_page();errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.goto(base);expect(page.locator('#homePreview')).to_contain_text('$5,075.00');page.screenshot(path=str(shots/'01-home.png'),full_page=True)
  page.locator('#launch').click();expect(page.locator('#pageTitle')).to_have_text('Overview');page.locator('#run').click();expect(page.locator('#notice')).to_contain_text('VERIFIED TAX TABLE');page.screenshot(path=str(shots/'02-overview.png'),full_page=True)
  page.get_by_role('button',name='Documents & intake',exact=True).click();expect(page.locator('#view')).to_contain_text('PDF text page 1');page.screenshot(path=str(shots/'03-documents.png'),full_page=True)
  page.locator('[id="edit-0.wages"]').fill('60050');page.locator('#run').click();expect(page.locator('#notice')).to_contain_text('VERIFIED TAX TABLE');page.get_by_role('button',name='Tax calculations',exact=True).click();expect(page.locator('#view')).to_contain_text('$5,081.00');page.screenshot(path=str(shots/'04-calculations.png'),full_page=True)
  page.get_by_role('button',name='Draft return',exact=True).click();page.get_by_role('button',name='1040:16',exact=True).click();expect(page.locator('.trace')).to_contain_text('IND2025-TABLE');page.screenshot(path=str(shots/'05-draft.png'),full_page=True)
  page.get_by_role('button',name='Review findings',exact=True).click();expect(page.locator('#view')).to_contain_text('tax table range');page.screenshot(path=str(shots/'06-review.png'),full_page=True)
  page.get_by_role('button',name='Workpapers',exact=True).click();page.screenshot(path=str(shots/'07-workpapers.png'),full_page=True)
  with page.expect_download() as d:page.locator('#xlsx').click()
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'out.xlsx';d.value.save_as(str(f));w=load_workbook(f,read_only=True,data_only=True);assert any(str(v)=='5081' for row in w['Draft Return Lines'].values for v in row);w.close()
  with page.expect_download() as d:page.locator('#zip').click()
  with tempfile.TemporaryDirectory() as tmp:
   f=Path(tmp)/'out.zip';d.value.save_as(str(f));assert 'workpapers.xlsx' in zipfile.ZipFile(f).namelist()
  page.reload();expect(page.locator('#pageTitle')).to_have_text('Workpapers');page.get_by_role('button',name='Documents & intake',exact=True).click();expect(page.locator('[id="edit-0.wages"]')).to_have_value('60050')
  other=browser.new_context();q=other.new_page();q.goto(base);expect(q.locator('#homePreview')).to_contain_text('$5,075.00');q.locator('#launch').click();q.get_by_role('button',name='Documents & intake',exact=True).click();expect(q.locator('[id="edit-0.wages"]')).to_have_value('60000');other.close()
  page.locator('#reset').click();expect(page.locator('#pageTitle')).to_have_text('Overview');page.get_by_role('button',name='Documents & intake',exact=True).click();expect(page.locator('[id="edit-0.wages"]')).to_have_value('60000')
  page.locator('#caseSelect').select_option('FIC-V3-19');expect(page.locator('#breadcrumb')).to_contain_text('FIC-V3-19');page.locator('#run').click();expect(page.locator('#notice')).to_contain_text('REVIEW REQUIRED');page.get_by_role('button',name='Review findings',exact=True).click();expect(page.locator('#view')).to_contain_text('MISSING_DOCUMENT')
  page.locator('#caseSelect').select_option('FIC-ENG-19');expect(page.locator('#breadcrumb')).to_contain_text('FIC-ENG-19');page.locator('#run').click();expect(page.locator('#notice')).to_contain_text('PARTIAL DRAFT');page.get_by_role('button',name='Reconciliation',exact=True).click();expect(page.locator('#view')).to_contain_text('$78,571.00');page.screenshot(path=str(shots/'08-reconciliation.png'),full_page=True)
  page.get_by_role('button',name='AuditGuard',exact=True).click();page.get_by_role('button',name='Load the integrated company').click();expect(page.locator('#breadcrumb')).to_contain_text('FIC-AG-01');page.locator('#confirm').check();page.get_by_role('button',name='Run integration').click();expect(page.locator('#view')).to_contain_text('Confirmed adjusted trial balance');page.screenshot(path=str(shots/'09-integration.png'),full_page=True);page.get_by_role('button',name='View tax reconciliation').click();expect(page.locator('#view')).to_contain_text('$1,470.00')
  for width in (1280,1024,768,390):
   page.set_viewport_size({'width':width,'height':900});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),width
  page.screenshot(path=str(shots/'10-mobile.png'),full_page=True);assert not errors,errors;browser.close()
 print('PASS: real Chromium landing, document extraction, edits and calculation, trace, review, XLSX and ZIP, reload, isolated browser, reset, blocked case, corporate reconciliation, AuditGuard, 5 viewport widths; no page errors')
finally:server.terminate();server.wait(timeout=10)
