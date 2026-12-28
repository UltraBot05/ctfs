import json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'))
print([k for k in d if k!='cases'],{k:d[k] for k in d if k!='cases'})
for c in d['cases']:
  print('=====',c['record']);print(c['specification']);print({k:(v if k!='observations' else [(o.get('name'),list(o),len(json.dumps(o))) for o in v]) for k,v in c.items() if k not in('record','specification')})
