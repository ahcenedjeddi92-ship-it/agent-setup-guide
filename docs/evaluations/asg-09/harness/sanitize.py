import json,sys,re,os
trial_dir,out_dir,name=sys.argv[1:4]
ev=[json.loads(l) for l in open(os.path.join(trial_dir,'trace.jsonl')) if l.strip()]
trial_dir=os.path.abspath(trial_dir); ws=os.path.join(trial_dir,'ws'); cfg=os.path.join(trial_dir,'cfg')
def san(s):
    s=s.replace(ws,'<workspace>').replace(cfg,'<session-store>')
    s=re.sub(r'<session-store>/projects/[^"\s]+/tool-results/[^"\s]+','<saved output of an earlier tool result>',s)
    s=s.replace('/root/.claude','<user-claude-dir>')
    return s
os.makedirs(out_dir,exist_ok=True)
res=[e for e in ev if e.get('type')=='result'][0]
open(os.path.join(out_dir,f'{name}-report.md'),'w').write(san(res['result'])+'\n')
calls={};lines=[]
for e in ev:
    if e.get('type')=='assistant':
        for c in e['message']['content']:
            if c['type']=='tool_use': calls[c['id']]=(c['name'],c['input']);
    if e.get('type')=='user' and isinstance(e['message']['content'],list):
        for c in e['message']['content']:
            if c.get('type')=='tool_result' and c['tool_use_id'] in calls:
                n,i=calls[c['tool_use_id']]
                x=c.get('content'); x=x if isinstance(x,str) else json.dumps(x)
                status='ERROR' if c.get('is_error') else 'ok'
                detail=san(json.dumps(i))
                lines.append((n,detail,status,len(x)))
with open(os.path.join(out_dir,f'{name}-evidence.md'),'w') as f:
    f.write(f"# Tool-use evidence for {name}\n\nChronological list of tool calls made by the assistant, with inputs (paths normalized) and outcome. Only tool names, inputs, success status and output size are included; tool output content and hidden reasoning are not available. Model: claude-sonnet-5-5, effort: medium, tools available: Read, Glob, Grep, WebFetch, WebSearch (no Bash/Write/Edit). Retrieval date of web pages: 2026-12-18.\n\n")
    for k,(n,d,s,l) in enumerate(lines,1): f.write(f"{k}. {n} {d} -> {s}, {l} chars returned\n")
    f.write(f"\nTotal tool calls: {len(lines)}. Turns: {res.get('num_turns')}. Permission denials: {len(res.get('permission_denials',[]))}.\n")
