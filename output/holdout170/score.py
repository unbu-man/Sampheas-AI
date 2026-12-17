from grade import *
import csv,validate
def score(file,final=False):
 records=pairs(file)
 for (i,side),entry in list(records.items()):
  if side=='gemma':
   records[i,'before']=dict(entry,reply=entry['prior'] or entry['reply'])
 j=judgments();rows=[];pending={}
 for i,c in cases.items():
  d=c.copy()
  for s in ('rules','before','gemma'):
   if (i,s) not in records:continue
   r=records[i,s];x=r['reply']
   ok,reason,blocked,how=grade(c,r,j)
   if ok==None:
    pending[reason]=short(how)
    continue
   if c['mode']=='career':out=x['message']+'\n'+'\n'.join(str(n)+'. '+v['question'] for n,v in enumerate(x['questions'],1))
   else:out=x['feedback' if c['mode']=='feedback' else 'answer']
   d[s]=dict(output=out,source=r['source'],status=x.get('status',x.get('matched')),reason=reason,blocked=blocked,method=how,digest=H(json.dumps(x,ensure_ascii=False,sort_keys=True)),**{'pass':ok})
  if {'gemma','rules','before'} <= set(d):rows.append(d)
 if not final:
  for p in sorted(pending):print(p,pending[p])
 print(len(records),'rows',len(rows),'pairs scored',len(pending),'pending')
 if final:
  assert len(rows)==len(cases)==170
  P('scored.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
  with P('paired-results.csv').open('w',encoding='utf-8-sig',newline='') as stream:
   fields=['id','role_id','role','group','question','text','expected']
   detail=['output','pass','reason','source','blocked','method']
   w=csv.writer(stream);w.writerow(fields+[s+'_'+k for s in ['rules','before','gemma'] for k in detail])
   for r in rows:w.writerow([r[f] for f in fields]+[r[s][k] for s in ['rules','before','gemma'] for k in detail])
  print(validate.run())
 return rows
if __name__=='__main__':score(sys.argv[1],len(sys.argv)>2)
