/* A provider is requested ONLY after a deliberate click; no iframe in initial HTML. */
(function () {
  'use strict';
  const isValid = function (value) {
    try {
      const u = new URL(value);
      return u.protocol === 'https:' && [
        'www.youtube-nocookie.com', 'open.spotify.com', 'w.soundcloud.com', 'www.tiktok.com'
      ].includes(u.hostname);
    } catch (_) { return false; }
  };
  document.addEventListener('click', function (event) {
    const button = event.target.closest('.gz-media-load');
    if (!button || button.disabled) return;
    const holder = button.closest('.gz-media-unit');
    if (!holder) return;
    const target = holder.querySelector('.gz-media-player');
    const uri = button.getAttribute('data-gz-embed') || '';
    const kind = button.getAttribute('data-gz-type');
    if (!target || !isValid(uri)) return;
    const iframe = document.createElement('iframe');
    iframe.src = uri;
    iframe.title = 'Player ' + (button.getAttribute('data-gz-name') || 'multimediale') + ': ' +
      (holder.querySelector('.gz-media-title')?.textContent || 'contenuto');
    iframe.loading = 'lazy';
    iframe.referrerPolicy = 'strict-origin-when-cross-origin';
    iframe.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
    iframe.setAttribute('allowfullscreen', '');
    iframe.className = kind === 'audio' ? 'gz-media-iframe-audio' : 'gz-media-iframe-video';
    target.appendChild(iframe);
    button.disabled = true;
    button.hidden = true;
    target.classList.add('gz-media-player-ready');
  });
}());
