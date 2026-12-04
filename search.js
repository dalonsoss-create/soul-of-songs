const query = document.querySelector('#query');
const cards = [...document.querySelectorAll('.card')];
const count = document.querySelector('#count');
const empty = document.querySelector('#empty');
const more = document.querySelector('#more');
const statusText = document.querySelector('#status');
const articles = document.querySelector('#articles');
let currentRequest;

function normalize(text) {
  return text.toLowerCase().normalize('NFKD').replace(/\p{M}/gu, '')
    .replace(/[^\p{L}\p{N}]+/gu, ' ').trim();
}

function filter() {
  currentRequest?.abort();
  more.hidden = true;
  const term = normalize(query.value);
  const words = term.split(' ');
  let matches = 0;
  for (const card of cards) {
    const titleAndArtist = normalize(card.dataset.search);
    card.hidden = !words.every(word => titleAndArtist.includes(word));
    if (!card.hidden) matches++;
  }
  count.textContent = term ? matches + (matches === 1 ? ' historia en la colección' : ' historias en la colección') : '';
  empty.hidden = matches !== 0;
}

const musical = /canci[oó]n|sencillo|cantante|cantautor|compositor|banda de|songwriter|single by|song by|song recorded|song written|rock band/i;

async function findPages(term, language, signal) {
  const params = new URLSearchParams({
    action: 'query', generator: 'search', gsrsearch: term, gsrlimit: '7',
    prop: 'extracts|pageprops', exintro: '1', explaintext: '1', exlimit: '7', exsectionformat: 'wiki',
    format: 'json', formatversion: '2', origin: '*'
  });
  const response = await fetch('https://' + language + '.wikipedia.org/w/api.php?' + params, {signal});
  if (!response.ok) throw new Error('HTTP ' + response.status);
  const data = await response.json();
  if (data.error) throw new Error(data.error.code);
  return (data.query?.pages || []).filter(page => !('disambiguation' in (page.pageprops || {})) &&
    musical.test((page.extract || '').slice(0,600))).sort((a,b) => a.index - b.index);
}

function showPage(page, language) {
  const item = document.createElement('li');
  const sections = page.extract.split(/^={2,} *(.*?) *={2,} *$/m);
  const intro = sections[0].trim();
  let context = '';
  for (let i = 1; i < sections.length; i += 2) {
    if (/inspiraci[oó]n|composici[oó]n|antecedentes|origen|significado|historia|background|writing|composition|inspiration/i.test(sections[i])) {
      context = sections[i+1]?.trim().split(/\n+/).find(line => line.length > 65) || '';
      if (context) break;
    }
  }
  const heading = document.createElement('h4');
  heading.textContent = page.title;
  const paragraph = document.createElement('p');
  const passage = context || intro.split(/\n+/)[0];
  const sentences = passage.match(/[^.!?]+(?:[.!?]+(?=\s|$)|$)/g) || [passage];
  paragraph.textContent = sentences.slice(0,3).join('').trim();
  paragraph.lang = language;
  const source = document.createElement('a');
  source.href = 'https://' + language + '.wikipedia.org/?curid=' + page.pageid;
  source.textContent = context ? 'Leer el contexto en Wikipedia' : 'Leer el artículo en Wikipedia';
  if (language === 'en') source.textContent += ' (inglés)';
  const listen = document.createElement('a');
  listen.href = 'https://www.youtube.com/results?' + new URLSearchParams({search_query:page.title + ' ' + query.value.trim() + ' official audio'});
  listen.textContent = 'Buscar grabaciones en YouTube';
  item.append(heading, paragraph, source, document.createTextNode(' · '), listen);
  articles.append(item);
}

async function searchArticles(event) {
  event.preventDefault();
  filter();
  const term = normalize(query.value);
  if (!term) { query.focus(); return; }
  const visible = cards.filter(card => !card.hidden);
  const exact = visible.find(card => normalize(card.querySelector('h3').textContent) === term);
  if (exact || visible.length === 1) {
    location.assign((exact || visible[0]).href);
    return;
  }
  const controller = new AbortController();
  currentRequest = controller;
  articles.replaceChildren();
  empty.hidden = true;
  more.hidden = false;
  document.querySelector('#wiki').open = false;
  window.songResearch(document.querySelector('#research'), query.value.trim());
  statusText.textContent = 'Buscando contexto…';
  more.scrollIntoView({block:'start'});
  document.querySelector('#external').href = 'https://es.wikipedia.org/w/index.php?' + new URLSearchParams({search:term});
  const timer = setTimeout(() => controller.abort(), 15000);
  try {
    let language = 'es';
    let pages = await findPages(term, language, controller.signal);
    if (!pages.length) {
      language = 'en';
      pages = await findPages(term, language, controller.signal);
    }
    if (controller !== currentRequest || more.hidden) return;
    const candidates = pages.slice(0,4);
    if (candidates.length) {
      const first = candidates[0];
      const params = new URLSearchParams({action:'query', pageids:first.pageid, prop:'extracts', explaintext:'1', exsectionformat:'wiki', format:'json', formatversion:'2', origin:'*'});
      try {
        const response = await fetch('https://' + language + '.wikipedia.org/w/api.php?' + params, {signal:controller.signal});
        if (response.ok) first.extract = (await response.json()).query?.pages?.[0]?.extract || first.extract;
      } catch { /* The introductory text is already available. */ }
    }
    if (controller !== currentRequest || more.hidden) return;
    candidates.forEach(page => showPage(page, language));
    statusText.textContent = pages.length ? 'Contexto de Wikipedia para «' + query.value.trim() + '»' : 'No hemos encontrado una historia documentada. Prueba a añadir el nombre del artista.';
  } catch {
    if (controller === currentRequest && !more.hidden) statusText.textContent = 'La fuente externa no ha respondido. Puedes abrir la búsqueda directamente.';
  } finally { clearTimeout(timer); }
}

query.addEventListener('input', filter);
window.addEventListener('pageshow', filter);
document.querySelector('#search-form').addEventListener('submit', searchArticles);
document.querySelector('#reset').addEventListener('click', () => {
  query.value = '';
  filter();
  query.focus();
});
