#!/usr/bin/env python3
"""Find archived Soul of Songs stories and build an editorial review queue without altering the site."""
import argparse, hashlib, json, re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
BASE='https://dalonsoss-create.github.io/soul-of-songs/'
class Story(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.article=0;self.aside=0;self.current=None;self.buf=[];self.title='';self.paragraphs=[];self.sources=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs);href=attrs.get('href','')
        if tag=='article':self.article+=1
        if tag=='aside':self.aside+=1
        if tag=='a' and href:
            self.links.append(href)
            if self.article and not self.aside and href.startswith('https://') and not href.startswith(('https://wa.me/','https://musicbrainz.org/')) and href not in self.sources:self.sources.append(href)
        if tag=='h1' or (tag=='p' and self.article and not self.aside):
            self.current=tag;self.buf=[]
    def handle_data(self,data):
        if self.current:self.buf.append(data)
    def handle_endtag(self,tag):
        if tag==self.current:
            t=' '.join(' '.join(self.buf).split())
            if tag=='h1':self.title=t
            elif t:self.paragraphs.append(t)
            self.current=None;self.buf=[]
        if tag=='article' and self.article:self.article-=1
        if tag=='aside' and self.aside:self.aside-=1
def html(p):
    x=Story();x.feed(p.read_text(encoding='utf-8'));return x
def discover(repo,catalog):
    repo=repo.resolve()
    rows={}
    for path in ['index.html','historias.html']:
        for link in html(repo/path).links:
            if re.fullmatch(r'(?:historias/)?[a-zA-Z0-9-]+\.html',link) and link not in ('index.html','historias.html','estadisticas.html'):
                rows.setdefault(link,{})
    j=repo/'investigaciones.json'
    if j.exists():
        for r in json.loads(j.read_text()):
            if r.get('path'):rows[r['path']]=r
    cat={e['webUrl'].replace(BASE,''):e for e in catalog if e.get('webUrl','').startswith(BASE)}
    out=[]
    for rel,meta in sorted(rows.items()):
        p=(repo/rel).resolve()
        if not p.is_relative_to(repo) or not p.is_file():continue
        parsed=html(p)
        if not parsed.title or not parsed.paragraphs:continue
        signature=hashlib.sha256(p.read_bytes()).hexdigest()
        known=cat.get(rel)
        status='reviewed_script_present' if known else 'requires_editorial_script_and_source_check'
        if known and known.get('story_sha256') and known['story_sha256']!=signature:status='changed_story_requires_recheck'
        out.append(dict(path=rel,title=parsed.title,story_url=BASE+rel,story_sha256=signature,status=status,existing_slug=known.get('slug') if known else None,credit_hint=meta.get('credit'),sources=parsed.sources,paragraphs=parsed.paragraphs if status!='reviewed_script_present' else []))
    return out
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('repository',type=Path);a.add_argument('catalog',type=Path);a.add_argument('queue',type=Path);args=a.parse_args()
    rows=discover(args.repository,json.loads(args.catalog.read_text()))
    args.queue.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    from collections import Counter
    print(json.dumps(dict(Counter(r['status'] for r in rows)),ensure_ascii=False))
