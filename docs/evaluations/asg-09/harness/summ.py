import json,sys,collections
f=sys.argv[1]
ev=[json.loads(l) for l in open(f) if l.strip()]
print("event types:",collections.Counter((e.get('type'),e.get('subtype')) for e in ev))
for e in ev:
    t=e.get('type')
    if t=='assistant':
        for c in e['message']['content']:
            if c['type']=='tool_use': print('TOOL_USE',c['name'],json.dumps(c['input'])[:200])
            elif c['type']=='text': print('TEXT',len(c['text']))
    elif t=='user':
        m=e['message']['content']
        if isinstance(m,list):
            for c in m:
                if c.get('type')=='tool_result':
                    x=c.get('content'); x=x if isinstance(x,str) else json.dumps(x)
                    print('  RESULT',('ERR ' if c.get('is_error') else '')+x[:120].replace('\n',' '))
                elif c.get('type')=='text': print('USER_TEXT',c['text'][:300].replace('\n',' '))
        else: print('USER',m[:300])
    elif t=='result':
        print('RESULT_EVENT',{k:e.get(k) for k in ('subtype','is_error','num_turns','duration_ms','total_cost_usd','terminal_reason','permission_denials')})
