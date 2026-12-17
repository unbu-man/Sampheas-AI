"""Independent local stress test, excluded from the T4 benchmark."""
import collections,csv,json,itertools,sys,zipfile,tempfile
from pathlib import Path
with tempfile.TemporaryDirectory() as temp:
    with zipfile.ZipFile("bundle.zip") as z:
        for path in z.namelist():
            if path.startswith(("sampheas_ai/","before/","output/")):z.extract(path,temp)
    sys.path.insert(0,temp)
    from before.career import matching_careers as previous
    from sampheas_ai.career import matching_careers as updated
    from sampheas_ai.web import assistant_roles
    roles=assistant_roles()
    rows=[]
    def check(group,text,target):
        def classify(matcher):
            options=matcher(text,roles)
            if len(options)!=1:return 'clarify'
            return options[0]['id']
        rows.append(dict(group=group,input=text,target=target,before=classify(previous),after=classify(updated)))
    for r in roles:
        title=r['khmer']
        for v in sorted(set(title[:i]+title[i+1:] for i in range(len(title)))):
            check('deletion','ខ្ញុំកំពុងត្រៀមខ្លួនដាក់ពាក្យសម្រាប់មុខតំណែង'+v+'ផង។',r['id'])
    for a,b in itertools.combinations(roles,2):
        check('two_roles','ខ្ញុំចង់ហាត់សម្ភាសន៍ជា'+a['khmer']+' ឬ '+b['khmer']+'។','clarify')
    for phrase in ['មេចុងភៅនៅឃ្លាំង','អ្នកថតរូប','គ្រូភាសាអង់គ្លេស','អ្នកបើកឡាន','អ្នករត់តុ','វិស្វករសំណង់','អ្នកបកប្រែ','ជាងកាត់សក់','ស្ថាបត្យករ','គិលានុបដ្ឋាក']:
        check('unsupported','ខ្ញុំចង់ធ្វើជា'+phrase+'។','clarify')
    with open('title-stress.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    counts={}
    for k in ('deletion','two_roles','unsupported'):
        part=[r for r in rows if r['group']==k]
        counts[k]={'total':len(part),**{s:sum(r[s]==r['target'] for r in part) for s in ['before','after']},
                   'wrong_role_after':sum(r['after'] not in ('clarify',r['target']) for r in part)}
    print(counts)
    Path('title-stress.json').write_text(json.dumps(counts,indent=2))
