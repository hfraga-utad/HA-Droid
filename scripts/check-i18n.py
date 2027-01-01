#!/usr/bin/env python3
"""Vergleicht die Übersetzungen mit den englischen Texten im Code: was fehlt, was gibt es nicht mehr. Aufruf im Hauptordner."""
import re,glob,json
def lit(s,i,kind):
    """Liest ein Textliteral ab s[i]=='"'; gibt (Text mit {k}, Ende). Platzhalter als \x00"""
    o='';i+=1
    while s[i]!='"':
        c=s[i]
        if c=='\\': o+={'n':'\n','t':'\t'}.get(s[i+1],s[i+1]); i+=2; continue
        if kind=='kt' and c=='$' and s[i+1]=='{' or kind=='py' and c=='{':
            d=0; i+=1 if kind=='kt' else 0
            while True:
                if s[i]=='"': i=skip(s,i)
                elif s[i]=='{': d+=1
                elif s[i]=='}':
                    d-=1
                    if d==0: break
                i+=1
            o+='\x00'; i+=1; continue
        if kind=='kt' and c=='$' and re.match(r'[A-Za-z_]',s[i+1]): i+=1+len(re.match(r'\w+',s[i+1:]).group(0)); o+='\x00'; continue
        o+=c; i+=1
    return o,i+1
def skip(s,i):
    i+=1
    while s[i]!='"':
        if s[i]=='\\': i+=1
        elif s[i]=='$' and s[i+1]=='{':
            d=0;i+=1
            while True:
                if s[i]=='"': i=skip(s,i)
                elif s[i]=='{': d+=1
                elif s[i]=='}':
                    d-=1
                    if d==0: break
                i+=1
        i+=1
    return i
def calls(s,kind):
    for m in re.finditer(r'(?<![\w.])tr\(',s):
        if re.search(r'(def|fun) $',s[:m.start()]): continue
        i=m.end(); args=['']; d=0; other=False
        while True:
            c=s[i]
            if c=='"':
                if kind=='py' and s[i-1] not in 'f': t,i=lit(s,i,'raw')
                else: t,i=lit(s,i,kind)
                args[-1]+=t; continue
            if c in '([{': d+=1
            if c in ')]}':
                if d==0: break
                d-=1
            if c==',' and d==0: args.append('')
            elif d==0 and c not in ' \n+f' and kind=='py' or kind=='kt' and d==0 and c not in ' \n+': 
                if not args[-1].endswith('\x01'): args[-1]+='\x01'
            i+=1
        yield m.start(),args
def num(t):
    k=-1
    def f(_):
        nonlocal k;k+=1;return '{%d}'%k
    return re.sub('\x00',f,t)
def kt():
    out={}
    for f in sorted(glob.glob('app/src/main/java/de/drsilv/hapocket/*.kt')):
        s=open(f).read()
        for p,a in calls(s,'kt'):
            line=s[s.rfind('\n',0,p)+1:p]
            if re.search(r'AppLog\.[iew]\(',line) or '//' in line: continue
            e=a[1] if len(a)>1 else '?'
            out.setdefault(num(e.replace('\x01','\x02')),f.split('/')[-1])
    return out
def py():
    out={}
    for f in sorted(glob.glob('app/src/main/assets/hapocket/*.py')):
        s=open(f).read()
        for p,a in calls(s,'py'):
            a=[x for x in a]
            out.setdefault(num(a[2] if len(a)>2 else repr(a)),f.split('/')[-1])
    return out
def show(title,items):
    if items: print(f'{title} ({len(items)})'); [print('   ',json.dumps(i,ensure_ascii=False)) for i in items]
if __name__=='__main__':
    A='app/src/main/assets/hapocket/'
    ai=re.findall(r'"([A-Z][^"]*)"',open(A+'ai_setup.py').read())
    for name,path,used,extra in (('App','app/src/main/resources/lang',kt(),['Start']),('Integration',A+'texts',py(),[num(re.sub(r'\{[^{}]*\}','\x00',x)) for x in ai])):
        for f in sorted(glob.glob(path+'/*.json')):
            have=json.load(open(f))
            show(f'{name} {f[-7:-5]}: not in the code any more',[k for k in have if k not in used and k not in extra])
            if name!='App': show(f'{name} {f[-7:-5]}: missing',[k for k in used if k not in have and '\x01' not in k and k])
    def flat(o,p=''): return {k2:v2 for k,v in o.items() for k2,v2 in (flat(v,p+k+'.') if isinstance(v,dict) else {p+k:v}).items()}
    en=flat(json.load(open(A+'translations/en.json')))
    for f in sorted(glob.glob(A+'translations/*.json')): show(f'Home Assistant {f[-7:-5]}: missing',[k for k in en if k not in flat(json.load(open(f)))])
