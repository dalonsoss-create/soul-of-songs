/* Identify the song before extracting evidence. Spanish and English pages are
   connected by a language link so two recordings with the same title cannot mix. */
const SongReader = (() => {
  const clean = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const base = s => clean(s.replace(/\s*\([^()]+\)\s*$/,''));
  async function api(lang, params, signal) {
    const url = new URL('https://' + lang + '.wikipedia.org/w/api.php');
    url.search = new URLSearchParams({format:'json',formatversion:2,origin:'*', ...params});
    const response = await fetch(url,{signal:AbortSignal.any([signal,AbortSignal.timeout(11500)])});
    if (!response.ok) throw Error(response.status);
    const data = await response.json();
    if (data.error) throw Error(data.error.code);
    return data;
  }
  async function discover(term,lang,signal) {
    const first = await api(lang,{action:'query',generator:'search',gsrsearch:term,gsrlimit:12,
      prop:'description|extracts|pageprops|langlinks',exintro:1,explaintext:1,exsentences:2,exlimit:12,
      lllang:lang==='es'?'en':'es'},signal);
    const q=clean(term);
    return (first.query?.pages||[]).flatMap(page => {
      const title=base(page.title);
      const desc=page.description||'';
      const identity=clean(desc+' '+(page.extract||'').slice(0,350));
      const song=/\b(song|single|cancion|sencillo|balada|tema musical|composicion musical|himno|instrumental piece)\b/.test(clean(desc)||identity.slice(0,230));
      if (!song || 'disambiguation' in (page.pageprops||{}) || /\((película|álbum|film|album|serie de televisión)\)/i.test(page.title)) return [];
      const queryWords=q.split(' ');
      if (!((' '+q+' ').includes(' '+title+' ') || (' '+title+' ').includes(' '+q+' '))) return [];
      if (queryWords.some(w=>!title.split(' ').includes(w) && !identity.split(' ').includes(w))) return [];
      const score=(title===q?100:75) + (lang==='es'?2:0) - (page.index||1)/100;
      return [{page,lang,score}];
    });
  }
  async function find(term,signal) {
    const results=await Promise.allSettled(['es','en'].map(lang=>discover(term,lang,signal)));
    if(results.every(r=>r.status==='rejected')) throw Error('sources unavailable');
    const all=results.flatMap(r=>r.status==='fulfilled'?r.value:[]).sort((a,b)=>b.score-a.score);
    return all.filter((r,i)=>!all.slice(0,i).some(other=>other.lang!==r.lang &&
      (other.page.langlinks||[]).some(l=>l.title===r.page.title)));
  }
  const clues = {
    meaning: /(?:^|[^\p{L}])(trata de|trata sobre|habla de|narra|relata|describe|cuenta la historia|se refiere a|alude a|met[aá]fora|significa|expresa|representa|critica|aborda|refleja|es una reflexi[oó]n|is about|song about|tells the story|deals with|refers to|metaphor for|reflects|describes|explores|written from the perspective|meaning of the song|written about|es una despedida|le canta a|versa sobre|en memoria de|dedicada a|dedicado a|sobre la p[eé]rdida|habla sobre|es un homenaje|pays tribute|mourns|grieves|is a tribute|about the (?:loss|death|end|breakdown))(?=$|[^\p{L}])/iu,
    origin: /(?:^|[^\p{L}])(inspirad[ao]|inspiraci[oó]n|inspir[oó]|surgi[oó]|compuso|escribi[oó]|dedic[oó]|naci[oó]|inspired|inspiration|prompted|was grieving|came up with|began writing|started writing|idea for the song|wrote.{0,65}(after|while|when|about|as a|following|upon)|was written (?:after|following|in response|about)|dealt with .*grief by writing|compuesta (?:en memoria|en homenaje|tras)|en memoria de|en homenaje a|a ra[ií]z de|tras la (?:p[eé]rdida|muerte|ruptura)|a su hijo|homenaje a|motiv[oó]|dedi[có]|surgió de)(?=$|[^\p{L}])/iu
  };
  function choose(html,lang,title,url) {
    const doc=new DOMParser().parseFromString(html,'text/html');
    const result={meaning:[],origin:[]};
    let section='';
    let order=0;
    for(const node of doc.querySelectorAll('h2,h3,h4,p')) {
      if(node.tagName!=='P'){section=node.textContent;continue;}
      if(node.closest('table,aside,figure,blockquote,li') || /chart|lista.s de [eé]xit|referenc|certifica|cr[ií]tica|reviews?|critical reception|reception|reseñas|valoraci[oó]n|impacto|legacy|legado|personnel|awards|recepci[oó]n|otras versiones|cover versions|video musical|music video/i.test(section)) continue;
      const links=[];
      for(const sup of node.querySelectorAll('sup')) {
        const id=sup.querySelector('a')?.hash?.slice(1);
        let ref;
        try {ref=id && doc.getElementById(decodeURIComponent(id));} catch {}
        const external=ref?.querySelector('a.external[href^="http"]');
        if(external && !links.some(l=>l.url===external.getAttribute('href'))) links.push({url:external.getAttribute('href'),label:external.textContent.trim()});
        sup.remove();
      }
      const text=node.textContent.replace(/\[.*?\]/g,'').replace(/\s+/g,' ').trim();
      const sentences=typeof Intl.Segmenter==='function'?[...new Intl.Segmenter(lang,{granularity:'sentence'}).segment(text)].map(x=>x.segment.trim()):text.split(/(?<=[.!?])\s+/);
      for(const [i,sentence] of sentences.entries()){
        order++;
        if(sentence.length<40||sentence.length>730||/music video|video musical|videoclip|album cover|portada del|soundtrack album|the film is about/i.test(sentence)) continue;
        for(const [kind,re] of Object.entries(clues)){
          if(!re.test(sentence)) continue;
          if(kind==='origin' && /(?:escribi[oó]|wrote|noted) (?:que|that)|critic|reseñ|review|periodista|journalist|magazine|periódico|revista/i.test(sentence)) continue;
          if(kind==='origin' && !/inspir|a r[aá][ií]z|tras |al (?:ver|conocer|escuchar|perder)|mientras|cuando|despu[eé]s|durante|en memoria|en homenaje|para (?:su|una|un|la)|a su |a la memoria|sobre |recuerdo|grief|loss|written about|after |while |when |following|prompted|in response|came up with|in memory|tribute|for (his|her|the)|about (his|her|a |the )/i.test(sentence)) continue;
          const previous=sentences[i-1];
          const addContext=/^(él|ella|esto|este|esta|he |she |it |they |this |the latter)/i.test(sentence) && previous && previous.length<215;
          const next=sentences[i+1];
          const contextual=/inspir|significado|composi|background|writing|letra|lyrics|tem[aá]tica|origen/i.test(section);
          const collected=[sentence];
          if(addContext || (contextual && previous && previous.length<250))collected.unshift(previous);
          if(contextual && next && next.length<300)collected.push(next);
          const passage=collected.join(' ');
          const score=(/inspir|significado|composi|background|writing|letra|lyrics|tem[aá]tica|origen/i.test(section)?4:0)
             + (links.length?3:0) + (lang==='es'?3:0) + (kind==='origin' && /inspir|surgi|naci|after|al (ver|leer)|tras |mientras|cuando/i.test(sentence)?5:0)
             + (kind==='meaning' && /trata|habla de|relata|is about|tells the story|met[aá]for|tema de/i.test(sentence)?4:0)
             - (/written by|escrita por|coautor|grammy|musical influences|estilo musical/i.test(sentence)?4:0)
             - order/10000;
          result[kind].push({passage,score,lang,title,url,links});
        }
      }
    }
    return result;
  }
  async function passages(candidate,signal) {
    const {lang,page}=candidate;
    const versions=[[lang,page.title],...(page.langlinks||[]).map(l=>[l.lang,l.title])];
    const results=await Promise.allSettled(versions.map(async ([language,title])=>{
      try {
      const data=await api(language,{action:'parse',page:title,redirects:1,prop:'text',disableeditsection:1},signal);
      const result=choose(data.parse.text,language,title,'https://'+language+'.wikipedia.org/?curid='+data.parse.pageid);
      if(result.meaning.length || result.origin.length) return result;
      } catch(error) { if(signal.aborted)throw error; }
      const data=await api(language,{action:'query',titles:title,redirects:1,prop:'extracts',explaintext:1,exsectionformat:'wiki'},signal);
      const entry=data.query.pages[0];
      const doc=document.implementation.createHTMLDocument();
      for(const line of (entry.extract||'').split(/\n+/)){
        const heading=line.match(/^=+ *(.*?) *=+$/);
        const node=doc.createElement(heading?'h2':'p');
        node.textContent=heading?heading[1]:line;doc.body.append(node);
      }
      return choose(doc.body.innerHTML,language,title,'https://'+language+'.wikipedia.org/?curid='+entry.pageid);
    }));
    if(results.every(r=>r.status==='rejected')) throw Error('article unavailable');
    const best={};
    for(const kind of ['meaning','origin']){
      const rows=results.flatMap(r=>r.status==='fulfilled'?r.value[kind]:[]).sort((a,b)=>b.score-a.score);
      best[kind]=rows.find(x=>x.passage!==best.meaning?.passage);
    }
    return best;
  }
  async function translate(p,signal) {
    if(p.lang==='es')return p.passage;
    const chunks=p.passage.match(/.{1,115}(?:\s|$)|\S+/gu)||[p.passage];
    // Keep sentences intact when they fit the translation endpoint's byte limit.
    const parts=new TextEncoder().encode(p.passage).length<=490?[p.passage]:chunks;
    const translated=await Promise.all(parts.map(async text=>{
      const url='https://api.mymemory.translated.net/get?'+new URLSearchParams({q:text,langpair:'en|es'});
      const r=await fetch(url,{signal:AbortSignal.any([signal,AbortSignal.timeout(11500)])}); if(!r.ok)throw Error(r.status);
      const data=await r.json();if(Number(data.responseStatus)!==200 || data.quotaFinished || !data.responseData?.translatedText)throw Error('translation');
      return new DOMParser().parseFromString(data.responseData.translatedText,'text/html').body.textContent;
    }));
    return translated.join(' ');
  }
  return {find,passages,translate};
})();
