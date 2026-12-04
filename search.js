const query = document.querySelector('#query');
const cards = [...document.querySelectorAll('.card')];
const more = document.querySelector('#more');
const statusText = document.querySelector('#status');
const answer = document.querySelector('#answer');
const choices = document.querySelector('#choices');
const evidence = document.querySelector('#evidence');
const heading = document.querySelector('#answer-title');
const norm = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
const el = (tag,text) => Object.assign(document.createElement(tag),{textContent:text});
function link(label,url) {const a=el('a',label);a.href=url;return a;}
let request;
function near(a,b) {
  if (a===b || b.startsWith(a)) return true;
  if (a.length<4 || Math.abs(a.length-b.length)>1) return false;
  let i=0,j=0,edits=0;
  while(i<a.length && j<b.length) {
    if(a[i]===b[j]){i++;j++;continue;}
    if(++edits>1)return false;
    if(a.length>=b.length)i++;
    if(b.length>=a.length)j++;
  }
  return edits+a.length-i+b.length-j<=1;
}
function matches(term,card) {
  const tokens=norm(card.dataset.search).split(' ');
  const words=term.split(' ').filter(w=>!['de','del','el','la','las','los','por','by'].includes(w));
  return words.every(w=>tokens.some(t=>near(w,t)));
}
function filter() {
  request?.abort();
  document.querySelector('#research')._abort?.abort();
  more.hidden=true;
  const term=norm(query.value);
  for(const card of cards) card.hidden=!matches(term,card);
  document.querySelector('#empty').hidden=!term || cards.some(c=>!c.hidden);
  document.querySelector('#count').textContent='';
}
function reset(){query.value='';filter();query.focus();query.scrollIntoView({block:'center'});}
function begin(){
  request?.abort();request=new AbortController();
  answer.replaceChildren();evidence.hidden=false;evidence.append(answer);choices.replaceChildren();evidence.open=false;
  document.querySelector('#research').replaceChildren();
  document.querySelector('#empty').hidden=true;
  more.hidden=false;
  heading.textContent=query.value.trim();
  return request;
}
function sources(section,p){
  const small=el('small','');
  small.append(link(p.lang==='es'?'Pasaje en español':'Pasaje en inglés',p.url),document.createTextNode(' · '),link('CC BY-SA','https://creativecommons.org/licenses/by-sa/4.0/'));
  const ref=p.links[0];
  if(ref)small.append(document.createTextNode(' · Referencia del pasaje: '),link(ref.label||new URL(ref.url).hostname,ref.url));
  section.append(small);
}
function research(term,artist="",writers=[]){
  window.songResearch(document.querySelector('#research'),term,artist,claim=>{
    if(more.hidden || !claim.text) return;
    const origin=/inspir|escribi[oó].*(?:tras|cuando|despu[eé]s|mientras)|wrote.*(?:after|while)|surgi[oó]/i.test(claim.text);
    const meaning=/song is about|canci[oó]n (?:habla|trata)|tells the story|narra la historia/i.test(claim.text);
    if(!origin && !meaning)return;
    const id=origin?'origin':'meaning';
    const slot=document.getElementById('evidence-'+id);
    if(!slot || slot.dataset.ready)return;
    slot.dataset.ready='true';slot.replaceChildren(el('p',claim.text),link(claim.name,claim.url));
  },writers);
}
async function read(candidate,control,alternates=[]) {
  const {signal}=control;
  const title=candidate.page.title;
  heading.textContent=title;
  choices.replaceChildren();answer.replaceChildren();
  if(alternates.length) offer(alternates,control,'¿Buscabas otra canción con ese título?');
  const blocks={};
  for(const [kind,label] of [['meaning','De qué habla'],['origin','Qué la inspiró']]){
    const section=el('section','');
    const body=el('div','');body.id='evidence-'+kind;section.append(el('h3',label),body);answer.append(section);
    blocks[kind]=body;
  }
  const songTitle=title.replace(/\s*\([^()]+\)\s*$/,'');
  statusText.textContent='Identificando a quienes escribieron la canción…';
  let credits={writers:[],performers:[]};
  try {credits=await Witnesses.credits(candidate.page,signal);} catch {}
  if(signal.aborted)return;
  research(songTitle,credits.performers[0]||'',credits.writers);
  statusText.textContent='Leyendo los pasajes sobre la letra y su composición…';
  let best={};
  try { best=await SongReader.passages(candidate,signal); } catch {}
  if(signal.aborted)return;
  await Promise.all(Object.entries(blocks).map(async ([kind,body])=>{
    const p=best[kind];
    if(!p){
      if(!body.dataset.ready)body.append(el('p',kind==='origin'?'Las fuentes consultadas no identifican un hecho concreto que inspirase esta canción.':'Las fuentes consultadas no explican el significado de la letra con claridad.'));
      return;
    }
    let text=p.passage;
    let original=false;
    try{text=await SongReader.translate(p,signal);}catch{original=true;}
    if(signal.aborted)return;
    body.dataset.ready='true';
    const para=el('p',text);
    if(original)para.lang='en';
    body.replaceChildren(para);sources(body,p);
    if(original)body.append(el('small',' Traducción no disponible.'));
  }));
  if(signal.aborted)return;
  statusText.textContent=candidate.page.description || '';
  const player=link('Buscar la grabación en YouTube','https://www.youtube.com/results?'+new URLSearchParams({search_query:title+' '+(candidate.page.description||'')+' official audio'}));
  answer.append(player);
}
async function addInterviewContext(section,row,control){
  if(row.url==='https://songexploder.net/elvis-costello')return;
  const {signal}=control;
  try {
    const candidates=await SongReader.find(row.title+' '+row.guest,signal);
    const song=candidates.find(c=>norm(c.page.title.replace(/\s*\([^()]+\)\s*$/,''))===norm(row.title));
    if(!song || signal.aborted)return;
    const evidence=await SongReader.passages(song,signal);
    const seen=new Set();
    for(const passage of [evidence.origin,evidence.meaning].filter(Boolean)){
      if(seen.has(passage.passage))continue;
      seen.add(passage.passage);
      let text=passage.passage;
      try{text=await SongReader.translate(passage,signal);}catch{}
      if(signal.aborted)return;
      if(seen.size===1)section.append(el('h4','Contexto de la composición · Wikipedia'));
      section.append(el('p',text));
      sources(section,passage);
    }
  }catch{ /* The indexed conversation remains accessible. */ }
}
function offer(rows,control,label){
  choices.append(el('p',label));
  for(const item of rows.slice(0,7)){
    const button=el('button',item.page.title+(item.page.description?' · '+item.page.description:''));
    button.type='button';button.addEventListener('click',()=>{const next=begin();read(item,next,rows.filter(r=>r!==item));});
    choices.append(button);
  }
}
async function submit(event){
  event.preventDefault();
  const term=query.value.trim();if(!norm(term)){reset();return;}
  filter();
  const local=cards.filter(c=>!c.hidden);
  const exact=local.find(c=>norm(c.querySelector('h3').textContent)===norm(term));
  if(exact || local.length===1){location.assign((exact||local[0]).href);return;}
  if(local.length>1){
    document.querySelector('#count').textContent='Elige la canción que quieres leer.';
    document.querySelector('#archivo').scrollIntoView({block:'start'});return;
  }
  const control=begin();
  statusText.textContent='Identificando la canción…';
  more.scrollIntoView({block:'start'});
  try{
    let interviews=[];
    try {interviews=await Witnesses.lookup(term);} catch {}
    if(control.signal.aborted)return;
    const searchOther=async()=>{
      const rows=await SongReader.find(term,control.signal);
      if(control.signal.aborted)return;
      if(rows.length){
        const tied=rows.filter(r=>Math.abs(r.score-rows[0].score)<3);
        if(tied.length>1){statusText.textContent='';offer(rows,control,'Hay varias canciones. Elige la que quieres leer.');}
        else await read(rows[0],control,rows.slice(1));
      }else{
        statusText.textContent='Prueba con el título y el artista para identificar la canción. Estas son las fuentes musicales encontradas para tu búsqueda.';
        research(term);evidence.open=true;
      }
    };
    if(interviews.length){
      statusText.textContent='Entrevistas en las que se habla de esta canción.';
      Witnesses.show(answer,interviews);evidence.before(answer);evidence.hidden=true;
      if(interviews.length===1)addInterviewContext(answer.lastElementChild,interviews[0],control);
      const other=el('button','Buscar otras coincidencias');other.type='button';
      other.onclick=()=>{evidence.hidden=false;statusText.textContent='Identificando otras coincidencias…';choices.replaceChildren();answer.replaceChildren();evidence.append(answer);searchOther().catch(()=>{if(!control.signal.aborted)statusText.textContent='No se han podido consultar otras coincidencias.';});};
      choices.append(other);return;
    }
    await searchOther();
  }catch{
    if(control.signal.aborted)return;
    statusText.textContent='No se ha podido identificar la canción. Puedes volver a buscar o consultar las fuentes musicales que están respondiendo.';
    research(term);evidence.open=true;
  }
}
document.querySelector('#search-form').addEventListener('submit',submit);
query.addEventListener('input',filter);
document.querySelector('#reset').addEventListener('click',reset);
document.querySelector('#restart').addEventListener('click',reset);
window.addEventListener('pageshow',filter);
