(() => {
    'use strict';

    // Volver al listado tal como estaba, con el filtro y la posición.
    const cameFromBlog = document.referrer &&
        new URL(document.referrer).origin === window.location.origin &&
        new URL(document.referrer).pathname.endsWith('/blog.html');
    if (cameFromBlog && window.history.length > 1) {
        document.querySelectorAll('.article-back').forEach(link => {
            link.addEventListener('click', event => {
                if (event.ctrlKey || event.metaKey || event.shiftKey) return;
                event.preventDefault();
                window.history.back();
            });
        });
    }

    const copy = document.querySelector('[data-copiar]');
    if (copy && navigator.clipboard) {
        copy.hidden = false;
        copy.addEventListener('click', async () => {
            try {
                await navigator.clipboard.writeText(copy.dataset.copiar);
                copy.textContent = 'Enlace copiado';
            } catch {
                copy.textContent = 'No se pudo copiar';
            }
            window.setTimeout(() => { copy.textContent = 'Copiar enlace'; }, 2500);
        });
    }

    const toc = document.querySelector('.article-toc');
    if (!toc) return;

    // En pantallas anchas el índice va al costado y queda abierto.
    const wide = window.matchMedia('(min-width: 1340px)');
    const sync = () => { toc.open = wide.matches; };
    sync();
    wide.addEventListener('change', sync);

    const entries = Array.from(toc.querySelectorAll('a')).map(link => ({
        link,
        heading: document.getElementById(link.getAttribute('href').slice(1))
    }));
    let pending = false;
    function mark() {
        pending = false;
        const passed = entries.filter(entry => entry.heading.getBoundingClientRect().top < 160);
        const current = passed[passed.length - 1];
        entries.forEach(entry => {
            if (entry === current) entry.link.setAttribute('aria-current', 'true');
            else entry.link.removeAttribute('aria-current');
        });
    }
    window.addEventListener('scroll', () => {
        if (pending) return;
        pending = true;
        window.requestAnimationFrame(mark);
    }, { passive: true });
    mark();
})();
