#!/usr/bin/env python3
"""Soul of Songs: upload one reviewed Short; plan by default."""
import argparse, fcntl, hashlib, json, os, re, subprocess, sys
from pathlib import Path

SITE = 'https://dalonsoss-create.github.io/soul-of-songs/'
SCOPES = ['https://www.googleapis.com/auth/youtube.upload',
          'https://www.googleapis.com/auth/youtube.readonly']
CHANNEL = 'Soul of Songs'

def require(ok, msg):
    if not ok:
        raise ValueError(msg)

def load(p):
    return json.loads(p.read_text(encoding='utf-8'))

def digest(p):
    with p.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def validate(p):
    m = load(p)
    slug = m['slug']
    require(re.fullmatch(r'[a-z0-9][a-z0-9-]{0,100}', slug), 'Slug inválido')
    require(m['qa_passed'] is True, 'Falta revisión QA humana')
    require(type(m['contains_synthetic_media']) is bool and type(m['made_for_kids']) is bool,
            'Completa las decisiones de divulgación y público')
    video = (p.parent / m['video']).resolve()
    require(video.is_file() and video.suffix.casefold()=='.mp4', 'No se encontró el MP4')
    require(digest(video)==m['sha256'], 'El vídeo ha cambiado desde la revisión')
    title, desc, tags = m['title'], m['description'], m['tags']
    marker = f'SoulOfSongs-ID: {slug}'
    require(isinstance(title,str) and 0<len(title)<=100 and not set('<>')&set(title), 'Título inválido')
    require(isinstance(desc,str) and SITE in desc and len((desc+'\n\n'+marker).encode())<=5000
            and not set('<>')&set(desc), 'Descripción inválida o sin enlace al sitio')
    require(isinstance(tags,list) and all(isinstance(t,str) and t.strip() for t in tags)
            and sum(len(t)+3 for t in tags)<=500, 'Etiquetas inválidas')
    sources=m['source_urls']
    require(isinstance(sources,list) and sources and all(isinstance(u,str) and
            u.startswith('https://') and u in desc and not u.startswith(SITE) for u in sources),
            'Faltan enlaces a fuentes en la descripción')
    raw=subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(video)])
    info=json.loads(raw)
    v=[s for s in info['streams'] if s['codec_type']=='video']
    a=[s for s in info['streams'] if s['codec_type']=='audio']
    require(len(v)==1 and (v[0]['width'],v[0]['height'])==(1080,1920) and v[0]['codec_name']=='h264'
            and len(a)==1 and a[0]['codec_name']=='aac', 'Se requiere 1080 × 1920, H.264 y AAC')
    require(60<=float(info['format']['duration'])<=180, 'Duración fuera de 60–180 s')
    return m, video, marker, {
        'snippet':{'title':title, 'description':desc+'\n\n'+marker,
                   'tags':tags, 'categoryId':'24','defaultLanguage':'es'},
        'status':{'privacyStatus':'public','selfDeclaredMadeForKids':m['made_for_kids'],
                  'containsSyntheticMedia':m['contains_synthetic_media']}}

def save(p, data):
    tmp=p.with_suffix('.tmp')
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as w:
        json.dump(data,w,ensure_ascii=False,indent=2); w.flush(); os.fsync(w.fileno())
    os.replace(tmp,p)
    fd=os.open(p.parent,os.O_DIRECTORY)
    try: os.fsync(fd)
    finally: os.close(fd)

def channel(api, channel_id):
    rows=api.channels().list(part='id,snippet,contentDetails',mine=True,maxResults=50).execute()
    items=rows['items']
    require(len(items)==1 and not rows.get('nextPageToken') and items[0]['id']==channel_id
            and items[0]['snippet']['title']==CHANNEL,
            'La cuenta autorizada no corresponde únicamente al canal Soul of Songs indicado')
    return items[0]['contentDetails']['relatedPlaylists']['uploads']

def ensure_new(api, playlist, title, marker, page_url):
    token = None
    ids=set()
    for _ in range(1000):
        response=api.playlistItems().list(part='contentDetails',playlistId=playlist,maxResults=50,
                                          **({'pageToken':token} if token else {})).execute()
        batch=[r['contentDetails']['videoId'] for r in response['items']]
        if batch:
            existing=api.videos().list(part='snippet',id=','.join(batch)).execute()['items']
            require(len(existing)==len(set(batch)), 'No se pudo verificar todo el historial; revisar en Studio')
            for item in existing:
                s=item['snippet']
                require(marker not in s['description'] and (not page_url or page_url not in s['description'])
                        and title.casefold().strip()!=s['title'].casefold().strip(),
                        'Posible duplicado en el canal: '+item['id'])
            ids.update(batch)
        token=response.get('nextPageToken')
        if not token: return
    raise ValueError('Historial demasiado extenso; detener y conciliar en Studio')

def verify(api, channel_id, vid):
    items=api.videos().list(part='snippet,status',id=vid).execute()['items']
    if (len(items)==1 and items[0]['snippet']['channelId']==channel_id
            and items[0]['status']['privacyStatus']=='public'
            and items[0]['status']['uploadStatus']=='processed'):
        return 'https://www.youtube.com/watch?v='+vid
    return None

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--channel-id',required=True)
    parser.add_argument('--ledger',type=Path,
                        default=Path.home()/'.local/state/soul-of-songs/uploads.json')
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--publish',action='store_true')
    mode.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    require(re.fullmatch(r'UC[A-Za-z0-9_-]{22}',args.channel_id), 'ID del canal inválido')
    m, video, marker, payload=validate(args.manifest)
    if not(args.publish or args.verify):
        print(json.dumps({'mode':'dry-run','channel_id':args.channel_id,'video':video.name,
                          'sha256':m['sha256'],'metadata':payload},ensure_ascii=False,indent=2))
        return
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    token=Path(os.environ['SOUL_YOUTUBE_TOKEN']).resolve()
    require(token.is_file() and token.stat().st_mode & 0o077==0,
            'El token debe guardarse fuera del repositorio con permisos 0600')
    credentials=Credentials.from_authorized_user_file(str(token),scopes=SCOPES)
    api=build('youtube','v3',credentials=credentials,cache_discovery=False)
    playlist=channel(api,args.channel_id)
    args.ledger.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    key=args.channel_id+':'+m['slug']
    fd=os.open(args.ledger.with_suffix('.lock'),os.O_CREAT|os.O_RDWR,0o600)
    with os.fdopen(fd,'w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        ledger=load(args.ledger) if args.ledger.exists() else {}
        entry=ledger.get(key)
        if args.publish:
            require(entry is None and not any(row.get('sha256')==m['sha256'] for row in ledger.values()),
                    'Ya hay un envío (o intento incierto); no se volverá a publicar')
            ensure_new(api,playlist,payload['snippet']['title'],marker,m.get('story_url'))
            entry={'state':'attempt_started','sha256':m['sha256']}
            ledger[key]=entry
            save(args.ledger,ledger)
            task=api.videos().insert(part='snippet,status',body=payload,notifySubscribers=False,
                media_body=MediaFileUpload(str(video),mimetype='video/mp4',
                                           resumable=True,chunksize=8*1024*1024))
            response=None
            while response is None:
                _,response=task.next_chunk(num_retries=0)
            vid=response['id']
            require(re.fullmatch(r'[A-Za-z0-9_-]{11}',vid),'YouTube devolvió un identificador inesperado')
            entry.update(state='submitted',video_id=vid)
            save(args.ledger,ledger)
        else:
            require(entry and entry.get('video_id'),'Sin ID confirmado; conciliar manualmente en Studio')
        url=verify(api,args.channel_id,entry['video_id'])
        if url:
            entry.update(state='public_processed',url=url)
            save(args.ledger,ledger)
        print(json.dumps(entry,indent=2))

if __name__=='__main__':
    try: main()
    except Exception as e:
        # HTTP exceptions can include credential-bearing upload URLs. Never echo them.
        msg=str(e) if type(e) is ValueError else type(e).__name__
        print('Detenido: '+msg,file=sys.stderr)
        sys.exit(1)
