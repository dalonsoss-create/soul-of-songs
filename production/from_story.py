"""Generate an editorial preview directly from the site's archived story."""
import argparse
import json
import re
import shutil
import tempfile
from html.parser import HTMLParser
from pathlib import Path
from narrate import narrate
from render import ROOT, render


class Paragraphs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.paragraphs = []
        self.text = None
        self.link = False

    def handle_starttag(self, tag, attrs):
        if tag == 'p':
            self.text = [] if not dict(attrs).get('class') else None
        if tag == 'a':
            self.link = True

    def handle_data(self, data):
        if self.text is not None and not self.link:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag == 'a':
            self.link = False
        if tag == 'p' and self.text is not None:
            self.paragraphs.append(' '.join(''.join(self.text).split()))
            self.text = None


def from_story(title, model, output, thumbnail=None):
    entries=json.loads((ROOT/'investigaciones.json').read_text())
    matches=[e for e in entries if title.casefold() in (e['title'].casefold(), e['id'].casefold())]
    if len(matches)!=1:
        raise ValueError("Choose one exact archived title or its story_id")
    story=matches[0]
    production=Path(__file__).parent
    with tempfile.TemporaryDirectory() as directory:
        work=Path(directory)
        for file in production.glob('*/episode.json'):
            if json.loads(file.read_text())['story_id']==story['id']:
                render(file,model,output,work,thumbnail=thumbnail)
                return
        parser=Paragraphs()
        parser.feed((ROOT/story['path']).read_text())
        sentences=[s for p in parser.paragraphs for s in re.split(r'(?<=[.!?])\s+',p) if s]
        if not sentences:
            raise ValueError("Story lacks narrative paragraphs")
        art_names=['mic','record','guitar','chair']
        shutil.copytree(production/'common',work/'art')
        episode=dict(title=story['title'],story_id=story['id'],pronunciation={})
        count=0
        while count<len(sentences) and sum(len(s.split()) for s in sentences[:count])<109:
            count+=1
        visited=set()
        while 0<count<=len(sentences) and count not in visited:
            visited.add(count)
            episode['scenes']=[[art_names[i%4],s] for i,s in enumerate(sentences[:count])]
            episode['scenes'].append(['chair','¿De qué canción quieres que contemos la historia?'])
            timeline=narrate(episode,model,work)
            if 45<=timeline['duration']<=60:
                file=work/'episode.json'
                file.write_text(json.dumps(episode,ensure_ascii=False))
                render(file,model,output,work,use_timeline=True,thumbnail=thumbnail)
                return
            count+=1 if timeline['duration']<45 else -1
        raise ValueError("Supply a curated episode.json to fit the 45–60 second slot")


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('title')
    parser.add_argument('model',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--thumbnail',type=Path)
    args=parser.parse_args()
    from_story(args.title,args.model,args.output,args.thumbnail)
