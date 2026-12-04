const query = document.querySelector('#query');
const cards = [...document.querySelectorAll('.card')];
function normalize(value) {
  return value.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}
function filter() {
  const words = normalize(query.value.trim()).split(/\s+/);
  const matches = cards.filter(card => {
    const haystack = normalize(card.dataset.search);
    card.hidden = !words.every(word => haystack.includes(word));
    return !card.hidden;
  }).length;
  document.querySelector('#count').textContent = query.value.trim() ? matches + (matches === 1 ? ' historia' : ' historias') : '';
  document.querySelector('#empty').hidden = matches !== 0;
}
query.addEventListener('input', filter);
window.addEventListener('pageshow', filter);
document.querySelector('#reset').addEventListener('click', () => {
  query.value = '';
  filter();
  query.focus();
});
