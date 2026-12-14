"""Local Excel reporting; strings never interpreted as formulas or links."""
import xlsxwriter
from decimal import Decimal
import json

def workbook(r,path):
    with xlsxwriter.Workbook(str(path),{'strings_to_formulas':False,'strings_to_urls':False}) as w:
        w.set_properties({'title':'Synthetic tax preparation workpapers','author':'TaxGuard AI'})
        header=w.add_format({'bold':True,'bg_color':'#183B56','font_color':'white','text_wrap':True}); money=w.add_format({'num_format':'#,##0.00;[Red](#,##0.00);–'}); wrap=w.add_format({'text_wrap':True,'valign':'top'})
        def sheet(name,cols,rows):
            s=w.add_worksheet(name); s.freeze_panes(2,0); s.set_column(0,len(cols)-1,27); s.merge_range(0,0,0,max(1,len(cols)-1),r['label'],header); s.write_row(1,0,cols,header)
            for i,row in enumerate(rows,2):
                for j,v in enumerate(row):
                    if isinstance(v,(int,float,Decimal)) and not isinstance(v,bool): s.write_number(i,j,float(v),money)
                    else: s.write_string(i,j,'' if v is None else json.dumps(v,default=str) if isinstance(v,(dict,list)) else str(v),wrap)
            s.autofilter(1,0,max(1,len(rows)+1),len(cols)-1)
        def records(name,rows,cols): sheet(name,cols,[[x.get(k) for k in cols] for x in rows])
        sheet('Engagement',['Field','Value'],[[k,r[k]] for k in ['id','year','entity','status','reviewer']]); records('Document Register',r['document_register'],['id','type','year','status']); records('Source Index',r['source_index'],['document','field','amount','location','method']); records('Review Issues',r['issues'],['code','detail']); sheet('Calculations',['Metric','Value'],list(r['calculation'].items())); records('Draft Return Lines',r['return_lines'],['form','line','amount','source','rule','status']); records('Prior Year Comparison',r['prior_comparison'],['field','prior','current','change','percent']); sheet('Client Requests',['Question','Status'],[[x,'Draft only'] for x in r['client_questions']]); sheet('Handoff',['Requirement','Status'],[['Review supporting evidence','Pending'],['Verify complete tax treatment','Pending'],['Filing','Prohibited'],*[[x,'Limitation'] for x in r['limitations']]])

        if r.get('version')=='3.0.0':
            records('Independent Review',r.get('review_checks',[]),['check','pass'])
            if r.get('reviewer_notes'): records('Reviewer Notes',r['reviewer_notes'],['id','code','status','detail'])
            if r.get('source_index'): records('Field Provenance',r['source_index'],['document','field','box','original','amount','location','method'])
            if r.get('document_register'): records('Document Versions',r['document_register'],['id','type','year','sha256','status','method'])
