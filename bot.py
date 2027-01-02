import re,json,os,urllib.request
def head(l):
    if l.count('|')<3 or l.startswith('#'): return None
    p=[x.strip() for x in l.split('|')]
    y=re.search(r'(19|20)\d\d',p[1])
    al=re.split(r'\s*[—–]\s*',p[1],maxsplit=1) if re.search('[—–]',p[1]) else re.split(r'\s+-\s+',p[1],maxsplit=1)
    return (p,int(y[0]),al[-1].strip()) if y and len(al)>1 else None
def parse(T):
 R={}
 for n,(mid,t) in enumerate(T):
     L=t.split('\n')
     for i,l in enumerate(L):
         h=head(l.strip())
         if not h:
             continue
         p,y,al=h;body=[];tag='';tags=[];rest=L[i+1:]
         if n+1<len(T) and not any(x.startswith('#') for x in rest) and not any(head(x) for x in T[n+1][1].split('\n')): rest=rest+T[n+1][1].split('\n')
         for x in rest:
             if x.startswith('#'):
                 tags+=re.findall(r'#[^\s#,;|\[\]()]+',x);continue
             if tags and x.strip(): break
             if x.startswith('ТРЕКЛИСТ') or head(x): break
             if x.strip() and not x.startswith('====='): body.append(x.strip())
         tags=[t for t in dict.fromkeys(tags) if not t[1:].isdigit()];tag=tags[0] if tags else ''
         fact=re.sub(r'^(Интересные факты|Инфосводка)\s*:\s*','',' '.join(body))
         cty=re.sub(r'\s*\[.*?\]','',p[-1]).strip() if len(p)>=5 else ''
         dur=next((x for x in p[3:] if re.match(r'~?\d+:\d\d',x)),'').split(' ')[0]
         R[(p[0].lower(),al.lower(),y)]=[p[0],al,y,[g.strip() for g in p[2].split(',')],cty,dur,tag,fact,mid,tags]
 return list(R.values())

def clean(al):
    # убирает кусок даты перед названием альбома
    months=r'январ|феврал|март|апрел|\bма[йя]\b|июн|июл|август|сентябр|октябр|ноябр|декабр|релиз|запис'
    while True:
        d=0;cut=None
        for i,c in enumerate(al):
            if c=='(': d+=1
            elif c==')':
                if d==0: cut=i+1;break
                d-=1
        if cut is None:
            m=re.match(r'^(.*?)\s+[—–]\s+',al)
            if m and re.search(months+r'|^(19|20)\d\d\b',m[1].split('(')[0].lower()): cut=m.end()
        if cut is None: return al
        rest=re.sub(r'^\s*[—–-]\s*','',al[cut:]).strip()
        if not rest: return al
        al=rest

def playlist(mid,m):
    t=m.get('text') or m.get('caption') or ''
    head=re.match(r'\W*плейлист\s*[:|]\s*(.+)',t.split('\n')[0],re.I)
    if not head: return None
    u=t.encode('utf-16-le');items=[]
    for e in m.get('entities') or m.get('caption_entities') or []:
        a=e['offset']*2;b=a+e['length']*2
        word=u[a:b].decode('utf-16-le')
        if e['type']=='text_link': items.append([word,e['url']])
        elif e['type']=='url':
            line=(u[:a].decode('utf-16-le').split('\n')[-1]).strip(' -—–:•')
            url=word if word.startswith('http') else 'https://'+word
            items.append([line or word,url])
    items=[x for x in items if x[1].startswith(('http://','https://'))]
    return [head[1].strip(),'',0,[],'','','','',mid,[],items]

def merge(old,add):
    k=lambda r:(r[0]+'|'+r[1]+'|'+str(r[2])).lower()
    ids={r[8] for r in add};ks={k(r) for r in add}
    return sorted([r for r in old if r[8] not in ids and k(r) not in ks]+add,key=lambda r:r[8])

def api(**p):
    url='https://api.telegram.org/bot'+os.environ['BOT_TOKEN']+'/getUpdates'
    q=urllib.request.Request(url,json.dumps(p).encode(),{'Content-Type':'application/json'})
    return json.load(urllib.request.urlopen(q,timeout=60))['result']

def main():
    posts={};lists={};offset=0
    while True:
        u=api(offset=offset,limit=100,allowed_updates=['channel_post','edited_channel_post'])
        if not u: break
        for x in u:
            offset=x['update_id']+1
            m=x.get('channel_post') or x.get('edited_channel_post')
            if m and m['chat'].get('username','').lower()=='noiserepository':
                t=m.get('text') or m.get('caption') or ''
                mid=m['message_id'];p=playlist(mid,m)
                if p: lists[mid]=p
                elif t.strip(): posts[mid]=t
    add=parse(sorted(posts.items()))+list(lists.values())
    print('posts',len(posts),'releases',len(add))
    old=json.load(open('data.json',encoding='utf-8'))
    before=json.dumps(old,ensure_ascii=False)
    for r in old+add: r[1]=clean(r[1])
    new=merge(old,add) if add else old
    new=[r for r in new if len(r)<11 or r[10]]
    if json.dumps(new,ensure_ascii=False)!=before:
        json.dump(new,open('data.json','w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))

if __name__=='__main__': main()
