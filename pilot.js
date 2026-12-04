/* Funciones gratuitas del piloto. Sin OAuth, claves ni servicios de pago. */
(() => {
  const clean = value => String(value || '').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,' ').trim();
  const personal = document.getElementById('personal-form');
  const song = document.getElementById('personal-song');
  const artist = document.getElementById('personal-artist');
  const status = document.getElementById('personal-status');
  if (personal && song) {
    // Solo interceptar las coincidencias ya publicadas, sin hacer peticiones a la IA.
    personal.addEventListener('submit', event => {
      const title=clean(song.value);
      const performer=clean(artist?.value);
      if (!title) return;
      const matches=[...document.querySelectorAll('#archivo .card')].filter(card => clean(card.querySelector('h3')?.textContent) === title);
      const match=matches.find(card => !performer || clean(card.dataset.search).includes(performer));
      if (!match) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (status) status.textContent = 'Ya tenemos esa historia. Te llevo directamente al archivo gratuito.';
      window.location.assign(match.href);
    }, true);
  }
  const footer=document.querySelector('footer');
  if (footer) {
    const share=document.createElement('a');
    const page=window.location.href.split('#')[0];
    const title=document.querySelector('main.story h1')?.textContent.trim() || 'Soul of Songs';
    share.href='https://wa.me/?text='+encodeURIComponent(title+' · Descubre la historia detrás de la música: '+page);
    share.textContent='Compartir por WhatsApp';
    share.target='_blank';
    share.rel='noopener noreferrer';
    share.setAttribute('aria-label','Compartir Soul of Songs por WhatsApp');
    footer.append(share);
  }
})();
