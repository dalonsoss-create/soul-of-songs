#!/usr/bin/env python3
"""From the repository archive to a reviewed local production queue, with no automatic upload."""
import argparse, concurrent.futures, json, subprocess, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent/'renderer'))
from discover import discover
def main():
    here=Path(__file__).resolve().parent
    a=argparse.ArgumentParser();a.add_argument('--repo',type=Path,required=True);a.add_argument('--catalog',type=Path,default=here/'episodes/catalog.json');a.add_argument('--output',type=Path,required=True);a.add_argument('--voice',type=Path);a.add_argument('--jobs',type=int,default=2);a.add_argument('--scan-only',action='store_true');a.add_argument('--qa-model',type=Path);args=a.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    catalog=json.loads(args.catalog.read_text());entries=discover(args.repo,catalog)
    (args.output/'review_queue.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2))
    approved={r['existing_slug'] for r in entries if r['status']=='reviewed_script_present'}
    to_review=[r['title'] for r in entries if r['status']!='reviewed_script_present']
    print(json.dumps({'approved_scripts':len(approved),'new_or_changed':to_review},ensure_ascii=False),flush=True)
    if args.scan_only:return
    if not args.voice:raise SystemExit('Pass --voice with prepared aligned .onnx')
    active=[e for e in catalog if e['slug'] in approved]
    work=args.output/'active_catalog.json';work.write_text(json.dumps(active,ensure_ascii=False,indent=2))
    def render(e):
        cli=[sys.executable,str(here/'renderer/render.py'),str(work),str(args.voice.resolve()),str(args.output),'--slug',e['slug']]
        status=subprocess.call(cli)
        if status:raise RuntimeError('Render failed: '+e['slug'])
        return e['slug']
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1,args.jobs)) as pool:
        for i in pool.map(render,active):print(i,flush=True)
    subprocess.run([sys.executable,str(here/'renderer/prepare_metadata.py'),str(work),str(args.output)],check=True)
    cmd=[sys.executable,str(here/'renderer/quality.py'),str(work),str(args.output)]
    if args.qa_model:cmd+=['--asr-model',str(args.qa_model.resolve())]
    subprocess.run(cmd,check=True)
if __name__=='__main__':main()
