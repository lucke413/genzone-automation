/* Gen-Zone publication labels; local client clock, no external dependencies. */
(function () {
  'use strict';
  function update() {
    var now = Date.now() / 1000;
    document.querySelectorAll('time.gz-published-time[data-gz-timestamp]').forEach(function (el) {
      var t = Number(el.dataset.gzTimestamp);
      if (!Number.isFinite(t) || t <= 0) return;
      var age = Math.max(0, Math.floor(now - t));
      if (age < 60) el.textContent = 'Appena pubblicato';
      else if (age < 3600) {
        var m = Math.max(1, Math.floor(age / 60));
        el.textContent = m + (m === 1 ? ' minuto fa' : ' minuti fa');
      } else if (age < 86400) {
        var h = Math.floor(age / 3600);
        el.textContent = h + (h === 1 ? ' ora fa' : ' ore fa');
      } else if (age < 172800) el.textContent = 'Ieri';
      else el.textContent = el.dataset.gzDate || el.textContent;
    });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', update);
  else update();
  // No periodic network activity. Fresh enough for active readers without reloads.
  if (typeof document !== 'undefined') {
    document.addEventListener('visibilitychange', function () { if (!document.hidden) update(); });
  }
}());
