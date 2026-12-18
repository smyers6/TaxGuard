"""Calendar 2025 fictional domestic C corporation. Whole USD inputs."""
from lab import run, pdf, rate, policy, D, rnd
from io import BytesIO
import json

BASE=[880000,704000,6000,10000,20000,28000,24000]
LABELS=['Revenue','Operating expenses','Business meals','Regulatory penalties','Book depreciation','Tax depreciation','Estimated payments']
NAME='Northstar Financial Solutions, Inc.'
SCOPE=['Calendar 2025 domestic C corporation, federal only, USD.','No COGS, income tax provision or other adjustments.','No NOL, special deductions, credits, foreign items or AMT.','No state or local taxes, penalties on underpayment or interest modeled.','Qualifying documented meals, no exception to 50% limit.','Government violation penalty with no statutory exception.','Tax depreciation supplied by a separately validated fictional schedule.']

def model(values, flags):
    if len(values)!=7 or any(type(x)!=int or not 0<=x<=999999999 for x in values):
        raise ValueError('Enter all seven amounts in whole dollars between 0 and 999,999,999.')
    if len(flags)!=3 or any(type(x)!=bool for x in flags):
        raise ValueError('Check the adjustment choices.')
    r,o,m,f,b,t,p=map(D,values)
    book=r-o-m-f-b
    diff=[m-rnd(m*D(policy['meal_fraction'])),f,b-t]
    a,c,d=[v if on else D(0) for v,on in zip(diff,flags)]
    income=book+a+c+d
    if min(book,book+d,income)<0:
        raise ValueError('Loss comparisons need a separate NOL review. Increase revenue or reduce expenses.')
    rows=[dict(cat=k,label=l,value=str(v),accepted=True,year='2025',ref='Northstar / '+l)
          for k,l,v in zip([0,2,2,6,3,18,1,19,20],LABELS[:5]+[LABELS[6],'Cost of sales','Permanent','Temporary'],[r,o,m,f,b,p,0,a+c,d])]
    project=dict(name=NAME,year='2025',entity='C corporation',jur='US federal',confirm=True,
                 rows=rows,entries=[],plans=[],review=[],log=[],sourceNotes=SCOPE,notes=' '.join(SCOPE))
    cur=run(project)['current']
    tax=cur[3]
    if cur[1]!=book or cur[2]!=income or tax!=rnd(income*rate) or cur[5]!=tax-p:
        raise ValueError('Reconciliation failed.')
    return dict(values=values,flags=flags,project=project,book=book,expenses=r-book,perm=a+c,temp=d,net=a+c+d,
                diff=diff,effects=[rnd(x*rate) for x in diff],income=income,tax=tax,due=tax-p,
                raw=rnd(book*rate),delta=tax-rnd(book*rate),rate=rate)

def schedules(q):
    x=model(q['values'],q['flags'])
    if not all(q['flags']): raise ValueError('Restore all required adjustments before exporting.')
    r,o,m,f,b,t,p=x['values']
    a,c,d=x['diff']
    plans=[['Version','Income','Tax','Balance','Tax change','Revenue','Operations','Meals','Fines','Book dep.','Tax dep.','Payments']]
    for i,v in enumerate([BASE,q['values']]+q.get('plans',[])[:20]):
        y=model(v,[True]*3)
        plans.append([['Original','Current'][i] if i<2 else 'Plan '+str(i-1),y['income'],y['tax'],y['due'],y['tax']-plans[1][2] if i else 0,*v])
    return {
    'Summary':[['DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING',NAME],['Federal taxable income',x['income']],['Regular tax',x['tax']],['Due / (excess)',x['due']],['Tie to deductions (expect zero)',r-o-m+a-t-x['income']],['Tax change vs. book basis',x['delta']],['Next step','Verify evidence and all omitted return fields.']],
    'Profile':[[NAME],['Synthetic educational case']]+[[s] for s in SCOPE],
    'Books':[[l,v,'Input / fictional ledger' if i<5 else 'External assumption'] for i,(l,v) in enumerate(zip(LABELS,x['values']))]+[['Expenses',x['expenses']],['Pretax income',x['book']]],
    'Bridge':[['Pretax income',x['book']],['Meals',a,'Permanent / Deductions'],['Penalties',c,'Permanent / Deductions'],['Depreciation',d,'Temporary / Timing'],['Taxable income',x['income']],['Permanent total',a+c],['Net adjustment',a+c+d]],
    'Deductions':[['Account','Book','Allowed','Tax impact'],['Operations',o,o,0],['Meals',m,m-a,x['effects'][0]],['Penalties',f,0,x['effects'][1]],['Depreciation',b,t,x['effects'][2]]],
    'Timing':[['Book',b],['External tax schedule',t],['Current difference',d],['Review future reversal','No MACRS election calculated']],
    'Federal':[['Income',x['income']],['Rate',rate],['Regular tax',x['tax']],['Before adjustments',x['raw']],['Change',x['delta']]],
    'Payments':[['Regular tax',x['tax']],['Estimated payments',p],['Due / (excess)',x['due']]],
    'Review':[['Review meals','Check receipts and business purpose. IRC 274'],['Review penalties','Inspect agency order for exceptions. IRC 162(f)'],['Timing','Confirm basis and Form 4562 support. IRC 167/168'],['Payments','Tie to payment confirmations.'],['Open','Verify identity, schedules and omitted taxes before reliance.']],
    'Planning':plans+[['Timing can reverse. Verify eligibility and cash outlay. No spending recommendation.']],
    'Draft 1120':[['DRAFT — EDUCATIONAL SIMULATION — NOT FOR FILING'],['1a, 3 and 11',r],['20 depreciation',t],['27 deductions',r-x['income']],['28 and 30 taxable',x['income']],['J 1a, J 12 and 31',x['tax']],['J 14, J 23 and 33',p],['35 due' if x['due']>=0 else '36 excess',abs(x['due'])],['M-1 line 1',x['book']],['5a book depreciation',b],['5c meals',a],['5 other penalty',c],['8a tax depreciation',t],['10 income',x['income']],['Review','Identity, attachments and all omitted lines']],
    'References':[['IRS guidance checked 2026-12-17','Calendar 2025']]+[[n,'https://www.irs.gov/pub/irs-prior/'+n+'--2025.pdf'] for n in ['f1120','i1120','p463','p946']]}

def dispatch(path,raw):
    q=json.loads(raw)
    if path.endswith('/model'):return model(q['values'],q['flags'])
    tabs=schedules(q)
    if path.endswith('/sheets'):return tabs
    if q.get('sheet') in tabs:
        return pdf({'Northstar - 2025 USD - fictional':[['Draft - not for filing']],q['sheet']:tabs[q['sheet']]})
    if path.endswith('/pdf'):return pdf(tabs)
    import xlsxwriter
    out=BytesIO()
    wb=xlsxwriter.Workbook(out,{'in_memory':True})
    head=wb.add_format(dict(bg_color='#102D25',font_color='white',bold=True,font_size=14,valign='vcenter'))
    num=wb.add_format(dict(num_format='"$"#,##0.00;[Red]("$"#,##0.00);"$0.00"',font_color='#166044'))
    pct=wb.add_format(dict(num_format='0%'))
    formula={'Summary':{4:'Bridge!B7',5:'Federal!B5',6:'Payments!B5',7:'Books!B3-Deductions!C4-Deductions!C5-Deductions!C6-Deductions!C7-B4',8:'Federal!B7'},
             'Books':{10:'SUM(B4:B7)',11:'B3-B10'},'Bridge':{3:'Books!B11',4:'Books!B5*50%',5:'Books!B6',6:'Timing!B5',7:'SUM(B3:B6)',8:'B4+B5',9:'B8+B6'},
             'Timing':{3:'Books!B7',4:'Books!B8',5:'B3-B4'},'Federal':{3:'Bridge!B7',5:'ROUND(B3*B4,2)',6:'ROUND(Books!B11*B4,2)',7:'B5-B6'},
             'Payments':{3:'Federal!B5',4:'Books!B9',5:'B3-B4'}}
    for name,rows in tabs.items():
        sh=wb.add_worksheet(name)
        sh.hide_gridlines(2); sh.freeze_panes(2,1); sh.set_column(0,0,85 if name=='Profile' else 36)
        sh.set_column(1,11,20);sh.set_column(1,1,68 if name in ('Summary','Review','References','Timing','Draft 1120') else 22)
        sh.set_row(0,32);sh.merge_range('A1:D1','TaxGuard AI    /    2025    /    '+name,head)
        sh.write(1,0,'Fictional • Draft • Review required')
        for i,row in enumerate(rows,2):
            for j,v in enumerate(row):
                fmt=pct if name=='Federal' and i==3 else num if isinstance(v,(int,D)) else None
                if j==1 and i+1 in formula.get(name,{}):sh.write_formula(i,j,'='+formula[name][i+1],fmt,float(v))
                else:sh.write(i,j,v,fmt)
        sh.fit_to_pages(1,1);sh.set_landscape()
    wb.close()
    return out.getvalue()

