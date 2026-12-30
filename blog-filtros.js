(() => {
    'use strict';

    const grid = document.getElementById('blogGrid');
    const tools = document.getElementById('blogTools');
    if (!grid || !tools) return;

    const PAGE_SIZE = 12;
    // La primera tarjeta ocupa dos lugares: con 11 se completan las filas.
    const FIRST_PAGE = PAGE_SIZE - 1;
    // Cada tema del filtro agrupa las etiquetas que llevan las tarjetas.
    const TOPICS = [
        ['mantenimiento', 'Mantenimiento', ['mantenimiento', 'guia', 'guias', 'taller', 'motores', 'posventa']],
        ['historia', 'Historia', ['historia']],
        ['tecnologia', 'Tecnología', ['tecnologia', 'electromovilidad', 'innovacion', 'seguridad']],
        ['argentina', 'Argentina y rutas', ['argentina', 'rutas', 'agro', 'normativa', 'logistica']],
        ['flotas', 'Flotas', ['flotas', 'gestion de flotas', 'operacion', 'cadena de frio', 'equipamiento',
            'conductores', 'formacion', 'transporte pesado', 'aplicaciones', 'mineria', 'carrocerias']],
        // También recibe las etiquetas nuevas que no estén en ningún otro tema.
        ['mercado', 'Mercado y novedades', []]
    ];

    const BRANDS = [
        ['mercedes', 'Mercedes-Benz', /\b(mercedes|actros|eactros\d*|atego|1114|1620)\b/],
        ['scania', 'Scania', /\bscania\b/],
        ['volvo', 'Volvo', /\bvolvo\b/],
        ['iveco', 'Iveco', /\b(iveco|stralis)\b/],
        ['ford', 'Ford', /\bford\b/],
        ['volkswagen', 'Volkswagen', /\b(volkswagen|vw|constellation)\b/],
        ['man', 'MAN', /\bman\b/],
        ['daf', 'DAF', /\bdaf\b/],
        ['renault', 'Renault', /\brenault\b/]
    ];

    const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '')
        .toLowerCase().replace(/\s+/g, ' ').trim();

    const cards = Array.from(grid.querySelectorAll('.blog-card')).map(element => {
        const tag = normalize(element.querySelector('.blog-tag').textContent);
        const topic = TOPICS.find(item => item[2].includes(tag));
        const text = normalize(Array.from(element.querySelectorAll('.blog-tag, h3, p'), node => node.textContent).join(' '));
        const name = topic ? topic[0] : 'mercado';
        element.dataset.topic = name;
        return {
            element,
            text,
            slug: element.querySelector('a').getAttribute('href').split('/').pop().replace('.html', ''),
            topic: name,
            brands: BRANDS.filter(item => item[2].test(text)).map(item => item[0])
        };
    });

    const search = document.getElementById('blogSearch');
    const chips = document.getElementById('blogTopics');
    const brandSelect = document.getElementById('blogBrand');
    const status = document.getElementById('blogStatus');
    const empty = document.getElementById('blogEmpty');
    const more = document.getElementById('blogMore');
    const featured = document.querySelector('.blog-featured-card');
    const featuredHref = featured ? featured.getAttribute('href') : '';

    const params = new URLSearchParams(window.location.search);
    let topic = TOPICS.some(item => item[0] === params.get('tema')) ? params.get('tema') : '';
    let brand = '';
    const collections = new Map(Array.from(document.querySelectorAll('[data-coleccion]'), link => [
        link.dataset.coleccion,
        { link, title: link.querySelector('strong').textContent, slugs: new Set(link.dataset.notas.split(' ')) }
    ]));
    const collectionClear = document.getElementById('blogCollection');
    let collection = collections.has(params.get('coleccion')) ? params.get('coleccion') : '';
    let limit = FIRST_PAGE;
    search.value = params.get('q') || '';

    const addChip = (value, label, count) => {
        const button = document.createElement('button');
        button.type = 'button';
        button.dataset.topic = value;
        button.append(label + ' ');
        const number = document.createElement('span');
        number.textContent = count;
        button.append(number);
        chips.append(button);
    };
    addChip('', 'Todas', cards.length);
    TOPICS.forEach(([value, label]) => {
        const count = cards.filter(card => card.topic === value).length;
        if (count) addChip(value, label, count);
    });

    BRANDS.forEach(([value, label]) => {
        const count = cards.filter(card => card.brands.includes(value)).length;
        if (count) brandSelect.append(new Option(`${label} (${count})`, value));
    });
    brandSelect.value = params.get('marca') || '';
    if (brandSelect.selectedIndex < 0) brandSelect.value = '';
    brand = brandSelect.value;

    function render() {
        const query = normalize(search.value);
        const words = query.split(' ').filter(Boolean);
        const filtering = Boolean(topic || brand || collection || words.length);
        const matches = cards.filter(card => (!topic || card.topic === topic) &&
            (!collection || collections.get(collection).slugs.has(card.slug)) &&
            (!brand || card.brands.includes(brand)) &&
            words.every(word => card.text.includes(word)) &&
            // Sin filtros, la nota destacada ya se ve arriba.
            (filtering || card.element.querySelector('a').getAttribute('href') !== featuredHref));
        const visible = new Set(matches.slice(0, limit));

        cards.forEach(card => {
            card.element.hidden = !visible.has(card);
            card.element.classList.toggle('blog-card-wide', matches.length > 2 && card === matches[0]);
        });
        chips.querySelectorAll('button').forEach(button => {
            button.setAttribute('aria-pressed', String(!collection && button.dataset.topic === topic));
        });
        const above = filtering || matches.length === cards.length ? 0 : 1;
        const total = matches.length + above;
        status.textContent = matches.length
            ? `Mostrando ${visible.size + above} de ${total} ${total === 1 ? 'nota' : 'notas'}` : '';
        collectionClear.hidden = !collection;
        collectionClear.textContent = collection ? `Colección: ${collections.get(collection).title} ×` : '';
        collections.forEach((item, key) => {
            if (key === collection) item.link.setAttribute('aria-current', 'true');
            else item.link.removeAttribute('aria-current');
        });
        empty.hidden = matches.length > 0;
        more.hidden = visible.size >= matches.length;
        return matches;
    }

    function saveUrl() {
        const next = new URLSearchParams();
        if (topic) next.set('tema', topic);
        if (collection) next.set('coleccion', collection);
        if (brand) next.set('marca', brand);
        if (search.value.trim()) next.set('q', search.value.trim());
        const text = next.toString();
        try {
            window.history.replaceState(null, '', text ? `?${text}` : window.location.pathname);
        } catch {
            // Al abrir el archivo desde la PC algunos navegadores no permiten cambiar la dirección.
        }
    }

    function update() {
        limit = FIRST_PAGE;
        render();
        saveUrl();
    }

    chips.addEventListener('click', event => {
        const button = event.target.closest('button');
        if (!button) return;
        topic = button.dataset.topic;
        collection = '';
        update();
    });
    search.addEventListener('input', update);
    brandSelect.addEventListener('change', () => {
        brand = brandSelect.value;
        update();
    });
    document.getElementById('blogClear').addEventListener('click', () => {
        topic = brand = collection = brandSelect.value = '';
        search.value = '';
        update();
        search.focus();
    });
    collections.forEach((item, key) => {
        item.link.addEventListener('click', event => {
            if (event.ctrlKey || event.metaKey || event.shiftKey) return;
            event.preventDefault();
            topic = brand = brandSelect.value = search.value = '';
            collection = key;
            update();
            document.getElementById('notas').scrollIntoView();
        });
    });
    collectionClear.addEventListener('click', () => {
        collection = '';
        update();
        search.focus({ preventScroll: true });
    });
    more.addEventListener('click', () => {
        const previous = limit;
        limit += PAGE_SIZE;
        const next = render()[previous];
        if (next) next.element.querySelector('a').focus({ preventScroll: true });
    });

    tools.hidden = false;
    document.getElementById('blogSearchBox').hidden = false;
    render();
})();
