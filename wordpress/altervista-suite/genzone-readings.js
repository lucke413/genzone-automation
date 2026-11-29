(function () {
    const box = document.querySelector('.gzav-readings');
    if (!box) return;
    const url = box.dataset.url;
    const key = 'gzav-read:' + url;
    let counted = false;
    let busy = false;
    let timer;
    try { counted = sessionStorage.getItem(key) === '1'; } catch (_) {}
    async function refresh(increment) {
        if (busy || document.hidden) return;
        busy = true;
        try {
            const response = await fetch(url, {
                method: increment ? 'POST' : 'GET', credentials: 'omit', cache: 'no-store',
                headers: increment ? {'X-Genzone-Read': '1'} : {}
            });
            if (!response.ok) return;
            const data = await response.json();
            if (!Number.isSafeInteger(data.count) || data.count < 0) return;
            box.textContent = data.count.toLocaleString('it-IT') + (data.count === 1 ? ' lettura' : ' letture');
            box.hidden = false;
        } catch (_) {} finally { busy = false; }
    }
    function schedule() {
        clearTimeout(timer);
        if (document.hidden || counted || box.dataset.countable !== '1') return;
        timer = setTimeout(function record() {
            if (document.hidden || counted) return;
            if (busy) { timer = setTimeout(record, 500); return; }
            // An interrupted response can still have incremented the server counter.
            counted = true;
            try { sessionStorage.setItem(key, '1'); } catch (_) {}
            refresh(true);
        }, 8000);
    }
    refresh(false);
    schedule();
    document.addEventListener('visibilitychange', schedule);
    setInterval(function () { refresh(false); }, 60000);
})();
