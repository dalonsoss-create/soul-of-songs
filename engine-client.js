/* A paid job is created only after the visitor selects a composition and submits the GitHub request. */
(() => {
  const panel=document.querySelector('#investigator');
  const results=document.querySelector('#works');
  const status=document.querySelector('#work-status');
  const form=document.querySelector('#search-form');
  const input=document.querySelector('#query');
  const make=(tag,text)=>Object.assign(document.createElement(tag),{textContent:text});
  const norm=s=>s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const idPattern=/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/;
  let request, cache;
  async function catalog(){
    cache ??= fetch('investigaciones.json',{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error(r.status);return r.json();}).catch(error=>{cache=null;throw error;});
    return cache;
  }
  async function mb(type,search,signal){
    const params=new URLSearchParams({fmt:'json',...search});
    const r=await fetch('https://musicbrainz.org/ws/2/'+type+'?'+params,{signal:AbortSignal.any([signal,AbortSignal.timeout(10000)])});
    if(!r.ok)throw Error(r.status);return r.json();
  }
  function workLink(work,catalogue){
    const entry=catalogue.find(x=>x.id===work.id);
    const a=make('a',entry?'Leer gratis':'Solicitar investigación');
    a.href=entry?entry.path:'https://github.com/dalonsoss-create/soul-of-songs/issues/new?'+new URLSearchParams({title:'Soul · '+work.id,body:'Composición seleccionada: '+work.title+'\nhttps://musicbrainz.org/work/'+work.id+'\n\nAl enviar esta solicitud se consultará primero el archivo gratuito.'});
    return a;
  }
  function works(rows,catalogue){
    const list=make('ul','');
    for(const w of rows.filter(w=>idPattern.test(w.id)).slice(0,12)){
      const item=make('li',''),credits=(w.relations||[]).filter(r=>r.artist&&['writer','composer','lyricist'].includes(r.type)).map(r=>r.artist.name);
      item.append(make('strong',w.title),make('span',' · '+([w.disambiguation,...new Set(credits)].filter(Boolean).join(' · ')||'Consultar créditos')),document.createTextNode(' · '));
      const info=make('a','Ficha de la obra');info.href='https://musicbrainz.org/work/'+w.id;
      item.append(info,document.createTextNode(' · '),workLink(w,catalogue));list.append(item);
    }
    results.append(list);
  }
  async function open(){
    const term=input.value.trim().slice(0,160);
    if(!norm(term)){input.focus();return;}
    request?.abort();request=new AbortController();const {signal}=request;
    panel.hidden=false;panel.scrollIntoView({block:'start'});results.replaceChildren();status.textContent='Buscando obras y grabaciones…';
    let catalogue=[];
    try{catalogue=await catalog();}catch{}
    if(signal.aborted)return;
    const saved=catalogue.filter(x=>norm([x.title,x.credit,...(x.aliases||[])].join(' ')).includes(norm(term))||norm(x.title)===norm(term.split(/ de /i)[0]));
    for(const row of saved){
      const p=make('p','Historia disponible · ');const a=make('a',row.title+' · '+row.credit);a.href=row.path;p.append(a);results.append(p);
    }
    const parts=norm(term).split(/\s+de\s+/);
    const quoted=s=>'"'+s+'"';
    const workSearch=parts.length===2?'(work:'+quoted(parts[0])+' AND artist:'+quoted(parts[1])+') OR work:'+quoted(norm(term)):'work:'+quoted(norm(term))+' OR artist:'+quoted(norm(term))+' OR alias:'+quoted(norm(term));
    try{
      const data=await mb('work/',{query:workSearch,limit:10},signal);
      if(signal.aborted)return;
      works(data.works||[],catalogue);
      status.textContent=data.works?.length?'Elige la composición. Comprueba los créditos si hay títulos repetidos.':'Puedes buscar también por la persona que la grabó.';
    }catch{if(signal.aborted)return;status.textContent='El índice de composiciones no ha respondido. Puedes reintentar o buscar grabaciones.';}
    const button=make('button','Buscar por intérprete o grabación');
    button.type='button';results.append(button);
    button.onclick=async()=>{
      button.disabled=true;
      try{
        const q=parts.length===2?'recording:'+quoted(parts[0])+' AND artist:'+quoted(parts[1]):'recording:'+quoted(norm(term))+' OR artist:'+quoted(norm(term));
        const data=await mb('recording/',{query:q,limit:12},signal);if(signal.aborted)return;
        const seen=new Set();
        for(const rec of data.recordings||[]){
          const artist=(rec['artist-credit']||[]).map(c=>c.name).join(' / ');
          const label=rec.title+' · '+artist;if(seen.has(label)||!idPattern.test(rec.id))continue;seen.add(label);
          const p=make('p',''),b=make('button',label);b.type='button';p.append(b);results.append(p);
          b.onclick=async()=>{b.disabled=true;try{
            const r=await mb('recording/'+rec.id,{inc:'work-rels'},signal);if(signal.aborted)return;
            const linked=(r.relations||[]).filter(x=>x.type==='performance'&&x.work).map(x=>x.work);
            if(linked.length)works(linked,catalogue);else p.append(' Todavía no figura una composición vinculada.');
          }catch{if(!signal.aborted){p.append(' No se pudo consultar la grabación.');b.disabled=false;}}};
        }
        if(!seen.size)results.append(make('p','No se encontraron grabaciones con esa búsqueda.'));
      }catch{if(!signal.aborted){status.textContent='No se pudo consultar el índice de grabaciones.';button.disabled=false;}}
    };
  }
  document.querySelector('#deep-search').addEventListener('click',open);
  input.addEventListener('input',()=>{request?.abort();panel.hidden=true;});
  form.addEventListener('submit',async()=>{
    const term=norm(input.value);if(!term)return;
    try{
      const rows=await catalog();
      if(norm(input.value)!==term)return;
      const row=rows.find(x=>norm(x.title)===term||[x.credit,...(x.aliases||[])].some(a=>norm(x.title+" de "+a)===term||norm(x.title+" "+a)===term));
      if(row){location.assign(row.path);return;}
      if(!document.querySelector('.card:not([hidden])'))await open();
    }catch{}
  });
})();
