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

async function searchArticles(event) {
  event.preventDefault();
  filter();
  const term = normalize(query.value);
  if (!term) { query.focus(); return; }
  const controller = new AbortController();
  currentRequest = controller;
  articles.replaceChildren();
  more.hidden = false;
  statusText.textContent = 'Buscando artículos…';
  document.querySelector('#external').href = 'https://es.wikipedia.org/w/index.php?' + new URLSearchParams({search:term});
  const params = new URLSearchParams({action:'query', generator:'search', gsrsearch:term, gsrlimit:'6', prop:'extracts', exintro:'1', explaintext:'1', exsentences:'2', exlimit:'6', format:'json', formatversion:'2', origin:'*'});
  const timer = setTimeout(() => controller.abort(), 9000);
  try {
    const response = await fetch('https://es.wikipedia.org/w/api.php?' + params, {signal:controller.signal});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const data = await response.json();
    if (data.error) throw new Error(data.error.code);
    if (controller !== currentRequest || more.hidden) return;
    const pages = (data.query?.pages || []).sort((a,b) => a.index - b.index);
    for (const page of pages) {
      const item = document.createElement('li');
      const link = document.createElement('a');
      link.textContent = page.title;
      link.href = 'https://es.wikipedia.org/?curid=' + encodeURIComponent(page.pageid);
      item.append(link);
      if (page.extract) {
        const summary = document.createElement('p');
        summary.textContent = page.extract;
        item.append(summary);
      }
      articles.append(item);
    }
    statusText.textContent = pages.length ? 'Resultados para «' + query.value.trim() + '»' : 'Wikipedia no ha encontrado artículos.';
  } catch {
    if (controller === currentRequest && !more.hidden) statusText.textContent = 'No se pudieron cargar los artículos. Puedes abrir la búsqueda directamente.';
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
