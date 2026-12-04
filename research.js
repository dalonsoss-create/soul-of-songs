/* Each outlet is queried separately. A slow publisher cannot hide other findings. */
(() => {
  const outlets = [
    ['Jenesaispop', 'jenesaispop.com', 'es'],
    ['Rolling Stone', 'www.rollingstone.com', 'en'],
    ['uDiscover Music', 'www.udiscovermusic.com', 'en'],
    ['Songwriting Magazine', 'www.songwritingmagazine.co.uk', 'en']
  ];
  const fold = value => value.normalize('NFKD').replace(/\p{M}/gu,'').toLowerCase().replace(/[^\p{L}\p{N}]+/gu,' ').trim();
  const element = (tag, text) => Object.assign(document.createElement(tag), {textContent:text});
  function plain(html) {
    return new DOMParser().parseFromString(html || '', 'text/html').body.textContent.replace(/\s+/g,' ').trim();
  }
  function link(label, url) {
    const a = element('a',label);
    a.href = url;
    a.target = '_blank';
    a.rel = 'noopener';
    return a;
  }
  async function json(url, signal) {
    const response = await fetch(url, {signal});
    if (!response.ok) throw Error(response.status);
    return response.json();
  }
  let archive;
  function interviews(signal, term, artist) {
    archive ??= fetch('interviews.json').then(r => {
      if (!r.ok) throw Error(r.status);
      return r.json();
    }).catch(error => { archive = null; throw error; });
    const wanted = fold(term);
    return archive.then(rows => rows.map(([type,title,url,tags]) => {
      const match = fold(title + ' ' + tags).includes(wanted);
      const related = artist && fold(title).includes(fold(artist));
      return {type,title,url,match,related};
    }).filter(row => row.match || row.related).sort((a,b) => Number(b.match)-Number(a.match)).slice(0,4));
  }
  const narrative = /wrote|written|inspir|recor(?:ded|ding)|recalled|studio|compos|grab[óoa]|escrib|compus|estudio|entrevista|producer|productor|session|demo/i;
  async function press([name,host,lang], term, artist, signal) {
    const params = new URLSearchParams({search:term,per_page:'15',orderby:'relevance',_fields:'id,title,link,excerpt','search_columns[]':'post_title'});
    const posts = await json('https://' + host + '/wp-json/wp/v2/posts?' + params,signal);
    const wanted = fold(term);
    const unrelated = /lawsuit|trial|prosecut|reschedul|\btour\b|concert dates|add.{0,12}dates|\bsued\b|stolen|autobiograf|biopic|documental|laurel canyon|película|hemeroteca|subasta/i;
    const matches = posts.map(post => ({id:post.id,title:plain(post.title.rendered), copy:plain(post.excerpt?.rendered), url:post.link}))
      .filter(post => post.url.startsWith('https://') && fold(post.title).includes(wanted) && !unrelated.test(post.title+' '+post.copy));
    const ranked = matches.map(post => {
      const text = post.title + ' ' + post.copy;
      const credit = artist && fold(text).includes(fold(artist));
      const score = (credit ? 4 : 0) + (narrative.test(text) ? 2 : 0) + (/story behind|how .* wrote|making of|historia de|meaning behind|cómo se/i.test(text) ? 2 : 0);
      return {...post,score};
    }).sort((a,b) => b.score-a.score);
    const best = ranked.find(post => post.score >= 2 || /\/stories\/|\/interviews\/|music-features/.test(post.url));
    if (!best) return null;
    if (name !== 'Rolling Stone') {
      try {
        const article = await json('https://' + host + '/wp-json/wp/v2/posts/' + best.id + '?_fields=content',signal);
        if (!article.content?.protected && article.content?.rendered) {
          const doc = new DOMParser().parseFromString(article.content.rendered,'text/html');
          const paragraphs = [...doc.querySelectorAll('p')].map(p => p.textContent.trim());
          const relevant = paragraphs.filter(p => narrative.test(p) && !/subscribe|newsletter|cookie|copyright|suscr[ií]b/i.test(p));
          relevant.sort((a,b) => Number(fold(b).includes(wanted))-Number(fold(a).includes(wanted)));
          for (const paragraph of relevant) {
            if (excerpt(paragraph)) { best.copy = paragraph; break; }
          }
        }
      } catch { /* The search result still has the publisher's excerpt. */ }
    }
    return {...best,name,lang};
  }
  async function archiveArticle(term, signal) {
    const host = 'www.thisdayinmusic.com';
    const base = 'https://' + host + '/wp-json/wp/v2/';
    const params = new URLSearchParams({search:term,per_page:'4',subtype:'post'});
    const found = await json(base + 'search?' + params,signal);
    const wanted = fold(term);
    for (const result of found.slice(0,3)) {
      if (!result.url.startsWith('https://' + host + '/')) continue;
      const data = await json(base+'posts/'+result.id+'?_fields=content',signal);
      if (data.content?.protected || !data.content?.rendered) continue;
      const doc = new DOMParser().parseFromString(data.content.rendered,'text/html');
      const relevant = [...doc.querySelectorAll('p')].map(p => p.textContent.trim()).filter(p => fold(p).includes(wanted) && narrative.test(p));
      if (!relevant.length) continue;
      const passage = relevant.map(excerpt).find(Boolean);
      return {title:plain(result.title),url:result.url,copy:passage || '',lang:'en',name:'This Day in Music'};
    }
  }
  function excerpt(text) {
    const parts = text.match(/[^.!?]+[.!?]+(?=\s|$)/g) || [];
    const sentence = parts.find(p => narrative.test(p) && !/lyrics?|letra dice|\[|subscribe|newsletter/i.test(p) && p.trim().split(/\s+/).length >= 7 && p.trim().split(/\s+/).length <= 24);
    return sentence?.trim() || '';
  }
  async function spanish(passage,signal) {
    const url = new URL('https://api.mymemory.translated.net/get');
    url.search = new URLSearchParams({q:passage,langpair:'en|es'});
    const data = await json(url,signal);
    if (Number(data.responseStatus) !== 200 || data.quotaFinished) return '';
    return plain(data.responseData?.translatedText);
  }
  async function run(root, term, artist='') {
    root._abort?.abort();
    const controller = new AbortController();
    root._abort = controller;
    const signal = controller.signal;
    const status = element('p','Buscando entrevistas y reportajes…');
    status.setAttribute('role','status');
    const findings = element('div','');
    const sources = element('ul','');
    root.replaceChildren(element('h3','Qué cuentan las fuentes'),status,findings,sources);
    const current = () => root._abort === controller;
    let hits=0, failed=0;
    const timer = setTimeout(() => controller.abort(),16000);
    const requests = outlets.map(outlet => press(outlet,term,artist,signal));
    requests.push(archiveArticle(term,signal));
    const tasks = requests.map(async request => {
      const post = await request;
      if (!post || !current()) return;
      hits++;
      const item = element('li','');
      item.append(element('strong',post.name+' · '),link(post.title,post.url));
      sources.append(item);
      const passage = excerpt(post.copy);
      if (!passage) return;
      const note = element('p','');
      note.append(document.createTextNode(passage+' '),link(post.name,post.url));
      note.lang = post.lang;
      findings.append(note);
      if (post.lang === 'en') {
        try {
          const translation = await spanish(passage,signal);
          if (translation && current()) {
            note.lang='es';
            note.replaceChildren(document.createTextNode(translation+' '),link(post.name+' · traducción automática',post.url));
          }
        } catch { /* Readers can still see the attributed original. */ }
      }
    });
    tasks.push(interviews(signal,term,artist).then(rows => {
      if (!current()) return;
      for (const row of rows) {
        const name = row.type === 'exploder' ? 'Song Exploder' : 'Sodajerker';
        const item = element('li','');
        item.append(element('strong',row.match ? 'Entrevista · ' : 'Entrevista al artista · '),link(row.title+' · '+name,row.url));
        sources.append(item); hits++;
      }
    }));
    const outcomes = await Promise.allSettled(tasks);
    clearTimeout(timer);
    if (!current()) return;
    failed = outcomes.filter(r => r.status === 'rejected').length;
    status.textContent = hits ? (hits+' '+(hits===1?'fuente localizada.':'fuentes localizadas.')) : 'No hemos localizado una entrevista o un reportaje para esta búsqueda.';
    if (failed) status.textContent += ' Algunas fuentes no han respondido.';
  }
  window.songResearch = run;
  const article = document.querySelector('main.story article');
  if (article) {
    const title = document.querySelector('h1').textContent.trim();
    const artist = document.querySelector('.intro p')?.textContent.trim() || '';
    const panel = document.createElement('section');
    article.append(panel);
    run(panel,title,artist);
  }
})();
