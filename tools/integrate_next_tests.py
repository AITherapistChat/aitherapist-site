"""Integrate the reviewed test revisions and new derealization test into the site."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEP_SLUG = "depersonalizatsiya-derealizatsiya.html"


def update(path, transform):
    before = path.read_text(encoding="utf-8")
    after = transform(before)
    if before != after:
        path.write_text(after, encoding="utf-8")


def hub(html):
    html = html.replace("32 бесплатных психологических теста и самопроверки", "37 бесплатных психологических тестов и самопроверок")
    html = html.replace("32 бесплатных теста", "37 бесплатных тестов")
    for slug in ("lichnye-granitsy", "bessonnitsa", "zavisimost-ot-telefona"):
        html = html.replace(f"../assets/testy/{slug}-thumb.webp", f"../assets/testy/{slug}-v2-thumb.webp")
    html = html.replace("Девушка спокойно обозначает личное пространство, рядом ключ-талисман", "Человек решает, насколько открыть садовую калитку; рядом маленький ключ")
    html = html.replace("Девушка у ночного окна с чашкой чая и луной", "Человек не спит ночью у окна; рядом часы и маленький фонарь")
    html = html.replace("Девушка откладывает смартфон и смотрит в окно", "Человек откладывает телефон рядом с книгой и смотрит в окно")
    html = html.replace("Сложность сказать «нет», чувство вины за отказ и потеря времени на чужие дела.", "Трудность отказа, вина после него и привычка поздно замечать свой предел.")
    html = html.replace("Потеря контроля времени, эмоциональная привязка к экрану и влияние на сон и дела.", "Автоматические проверки, трудность остановиться и влияние на сон и дела.")
    if f'"url": "https://aitherapist.ru/testy/{DEP_SLUG}"' not in html:
        final = '{"@type": "ListItem", "position": 36, "name": "Тест на зависимость от телефона", "url": "https://aitherapist.ru/testy/zavisimost-ot-telefona.html"}'
        assert final in html
        html = html.replace(final, final + ',\n        {"@type": "ListItem", "position": 37, "name": "Тест на деперсонализацию и дереализацию", "url": "https://aitherapist.ru/testy/depersonalizatsiya-derealizatsiya.html"}')
    card = f'    <a href="{DEP_SLUG}">'
    if card not in html:
        marker = '  <div class="tests covers">\n'
        assert marker in html
        html = html.replace(marker, marker + '''    <a href="depersonalizatsiya-derealizatsiya.html">
      <img src="../assets/testy/depersonalizatsiya-derealizatsiya-thumb.webp" alt="Человек замечает ощущение отстранённости; рядом маленький камешек" width="96" height="96" loading="lazy">
      <b>Тест на деперсонализацию и дереализацию</b>
      <span>Самопроверка, 12 вопросов. Ощущение дистанции от себя или мира, тревога вокруг него и влияние на жизнь.</span>
      <em>Пройти · 3 минуты</em>
    </a>
''', 1)
    route = f'<a href="{DEP_SLUG}">Самопроверка отстранённости</a>'
    if route not in html:
        section = html.index('<h2 id="s-chego-nachat">')
        tbody = html.index('    <tbody>\n', section) + len('    <tbody>\n')
        row = '''      <tr><td data-label="Что вы замечаете у себя">Мир кажется нереальным или возникает ощущение дистанции от себя</td><td data-label="С чего начать"><a href="depersonalizatsiya-derealizatsiya.html">Самопроверка отстранённости</a> — 12 вопросов и разбор результата</td></tr>
'''
        html = html[:tbody] + row + html[tbody:]
    return html


def homepage(html):
    url = f'testy/{DEP_SLUG}'
    if f'href="{url}"' in html:
        return html
    marker = '        <a class="topic" href="testy/lichnye-granitsy.html"'
    position = html.index(marker)
    row = '        <a class="topic" href="testy/depersonalizatsiya-derealizatsiya.html"><b>Ощущение нереальности</b><span>самопроверка · 12 вопросов</span></a>\n'
    return html[:position] + row + html[position:]


def sitemap(xml):
    for slug in ("lichnye-granitsy", "bessonnitsa", "zavisimost-ot-telefona"):
        old = f'<loc>https://aitherapist.ru/testy/{slug}.html</loc><lastmod>2026-12-19</lastmod>'
        xml = xml.replace(old, f'<loc>https://aitherapist.ru/testy/{slug}.html</loc><lastmod>2026-12-27</lastmod>')
    url = f'https://aitherapist.ru/testy/{DEP_SLUG}'
    if url not in xml:
        xml = xml.replace('</urlset>', f'  <url><loc>{url}</loc><lastmod>2026-12-27</lastmod><changefreq>monthly</changefreq><priority>0.8</priority></url>\n</urlset>')
    return xml


def blog_link(html, sentence):
    if f'../testy/{DEP_SLUG}' in html:
        return html
    marker = '  <h2 id="faq">'
    assert marker in html
    return html.replace(marker, f'  <p>{sentence}</p>\n' + marker, 1)


update(ROOT / 'testy/index.html', hub)
update(ROOT / 'index.html', homepage)
update(ROOT / 'sitemap.xml', sitemap)
for filename, sentence in [
    ('derealizaciya', 'Если хотите описать частоту этих ощущений и их влияние на жизнь, пройдите <a href="../testy/depersonalizatsiya-derealizatsiya.html">самопроверку деперсонализации и дереализации</a>. Это способ подготовиться к разговору со специалистом, а не поставить себе диагноз.'),
    ('panicheskaya-ataka-chto-delat', 'Если во время тревоги мир кажется непривычным или появляется чувство дистанции от себя, <a href="../testy/depersonalizatsiya-derealizatsiya.html">самопроверка этих ощущений</a> поможет описать эпизоды. При новых острых физических симптомах нужна медицинская оценка без ожидания результата.'),
    ('trevoga-za-zdorove', 'Когда тревога сопровождается ощущением нереальности, полезно отдельно отметить его частоту и влияние на дела: для этого есть <a href="../testy/depersonalizatsiya-derealizatsiya.html">самопроверка отстранённости</a>. Она не определяет медицинскую причину.'),
    ('kak-spravitsya-s-trevogoy', 'Если вместе с тревогой возникает чувство, будто вы наблюдаете за собой со стороны, <a href="../testy/depersonalizatsiya-derealizatsiya.html">самопроверка деперсонализации и дереализации</a> поможет подобрать слова для описания эпизода врачу.'),
]:
    update(ROOT / 'blog' / f'{filename}.html', lambda html: blog_link(html, sentence))
