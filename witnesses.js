/* Indexed song-specific conversations can be found even if a public API is offline. */
const Witnesses = (() => {
  const clean = s => s.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  let index;
  async function lookup(query) {
    index ??= fetch('interviews.json').then(r => {
      if (!r.ok) throw Error(r.status);
      return r.json();
    }).catch(err => { index = null; throw err; });
    const wanted = clean(query);
    const matches = [];
    for (const [type,label,url,tags] of await index) {
      const split = label.indexOf(' - ');
      const guest = type === 'exploder' && split >= 0 ? label.slice(0,split) : label;
      const titles = type === 'exploder' && split >= 0 ? [label.slice(split+3)] : tags.split(' · ').filter(Boolean);
      for (const title of titles) {
        const keys = [title, guest, title+' '+guest, title+' de '+guest, guest+' '+title];
        if (keys.some(key => clean(key) === wanted)) matches.push({guest,title,url,type});
      }
    }
    return matches;
  }
  async function credits(page,signal) {
    const id=page.pageprops?.wikibase_item;
    if (!id) return {writers:[], performers:[]};
    async function entities(ids,props) {
      const params=new URLSearchParams({action:'wbgetentities',ids:ids.join('|'),props,languages:'es|en',format:'json',origin:'*'});
      const r=await fetch('https://www.wikidata.org/w/api.php?'+params,{signal:AbortSignal.any([signal,AbortSignal.timeout(3500)])});
      if(!r.ok)throw Error(r.status);
      return (await r.json()).entities;
    }
    const claims=(await entities([id],'claims'))[id]?.claims || {};
    const ids = key => (claims[key]||[]).filter(c=>c.rank!=='deprecated').map(c=>c.mainsnak.datavalue?.value?.id).filter(Boolean);
    const writers=[...new Set([...ids('P676'),...ids('P86')])];
    const performers=ids('P175');
    const all=[...new Set([...writers,...performers])].slice(0,45);
    if(!all.length)return {writers:[],performers:[]};
    const labels=await entities(all,'labels');
    const names=group=>group.map(i=>labels[i]?.labels?.es?.value||labels[i]?.labels?.en?.value).filter(Boolean);
    return {writers:names(writers),performers:names(performers)};
  }
  function show(root,rows) {
    for(const row of rows) {
      const section=document.createElement('section');
      const heading=document.createElement('h3');
      heading.textContent=row.title+' · '+row.guest;
      section.append(heading);
      if(row.url==='https://songexploder.net/elvis-costello'){
        for(const text of [
          'Elvis Costello vio a una cajera en un supermercado y se fijó en su expresión de desencanto. No sabía qué le pasaba cuando terminaba el turno. Ahí empezó el trabajo de escribir «Alison»: imaginar la vida de alguien a quien apenas había visto. En la entrevista con Song Exploder explica incluso la elección del nombre. Buscaba uno que le sonase inocente y que, al cantarlo, tuviera un punto de tristeza.',
          'Hay otra sorpresa al oírle desmontar la grabación. Para explicar cómo encontró el estribillo, Costello habla de escuchar a Joni Mitchell y de una canción que Thom Bell hizo para los Spinners. Un encuentro fugaz puso en marcha al personaje, pero para darle una voz tuvo que echar mano de la música que llevaba dentro. El episodio permite escuchar esas decisiones junto a los sonidos de la grabación de 1977.'
        ]) {const p=document.createElement('p');p.textContent=text;section.append(p);}
      }
      const a=document.createElement('a');a.href=row.url;a.textContent='Escuchar a '+row.guest+' en '+(row.type==='exploder'?'Song Exploder':'Sodajerker')+' ↗';section.append(a);
      root.append(section);
    }
  }
  return {lookup,credits,show};
})();
