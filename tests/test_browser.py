"""Testes no navegador: abrem o site no Chromium (Playwright) em desktop e celular."""
import pytest

from tests.conftest import DESKTOP, MOBILE, scroll_to

pytestmark = pytest.mark.browser

LARGURAS = [320, 360, 375, 414, 768, 1024, 1280, 1440]


# ------------------------------------------------------------------ carregamento
def test_sem_erros_de_javascript_ou_console(site):
    page = site.open(reduced_motion=False)
    scroll_to(page, page.evaluate("document.body.scrollHeight"))
    page.wait_for_timeout(300)
    assert page.errors == []


def test_intro_aparece_e_some_sozinha(site):
    page = site.open(reduced_motion=False, wait_ready=False)
    assert page.locator("#intro").is_visible()
    assert page.evaluate("document.body.classList.contains('is-loading')")

    page.wait_for_function("document.body.classList.contains('is-ready')", timeout=6000)
    page.wait_for_selector("#intro", state="detached", timeout=3000)
    assert not page.evaluate("document.body.classList.contains('is-loading')")


def test_rolagem_fica_travada_durante_a_intro(site):
    page = site.open(reduced_motion=False, wait_ready=False)
    assert page.evaluate("getComputedStyle(document.body).overflow") == "hidden"
    page.wait_for_function("document.body.classList.contains('is-ready')", timeout=6000)
    assert page.evaluate("getComputedStyle(document.body).overflow") != "hidden"


def test_quem_prefere_menos_animacao_pula_a_intro(site):
    page = site.open(reduced_motion=True, wait_ready=False)
    page.wait_for_function("document.body.classList.contains('is-ready')", timeout=1000)
    assert not page.locator("#intro").is_visible()


# ------------------------------------------------------------------ hero
def test_hero_mostra_titulo_cta_e_foto(site):
    page = site.open()
    titulo = page.locator(".hero__title")
    assert titulo.is_visible()
    assert "melhor versão" in titulo.inner_text()

    cta = page.locator(".hero .cta-pill")
    assert cta.is_visible()
    assert "wa.me/5534996363947" in cta.get_attribute("href")

    foto = page.locator(".hero__photo img")
    assert foto.evaluate("img => img.complete && img.naturalWidth > 0")


def test_foto_do_hero_fica_centralizada(site):
    page = site.open()
    centro_retrato, centro_pagina = page.evaluate(
        """() => {
            const r = document.querySelector('.hero__portrait').getBoundingClientRect();
            return [(r.left + r.right) / 2, document.documentElement.clientWidth / 2];
        }"""
    )
    assert abs(centro_retrato - centro_pagina) <= 2


# ------------------------------------------------------------------ imagens
@pytest.mark.parametrize("viewport", [DESKTOP, MOBILE], ids=["desktop", "celular"])
def test_todas_as_imagens_carregam(site, viewport):
    page = site.open(viewport=viewport)
    altura = page.evaluate("document.body.scrollHeight")
    for y in range(0, altura, 600):  # rola para disparar o loading="lazy"
        scroll_to(page, y)
    page.wait_for_function(
        "[...document.images].every(img => img.complete)", timeout=10000
    )
    quebradas = page.evaluate(
        "[...document.images].filter(img => img.naturalWidth === 0).map(img => img.getAttribute('src'))"
    )
    assert quebradas == []


# ------------------------------------------------------------------ layout
@pytest.mark.parametrize("largura", LARGURAS)
def test_sem_rolagem_lateral(site, largura):
    page = site.open(viewport={"width": largura, "height": 800}, mobile=largura < 768)
    larguras = page.evaluate(
        "[document.documentElement.scrollWidth, document.documentElement.clientWidth]"
    )
    assert larguras[0] <= larguras[1], f"conteúdo mais largo que a tela em {largura}px"


def test_header_ganha_fundo_ao_rolar(site):
    page = site.open()
    header = page.locator(".header")
    assert "is-scrolled" not in header.get_attribute("class")
    scroll_to(page, 600)
    assert "is-scrolled" in header.get_attribute("class")
    scroll_to(page, 0)
    assert "is-scrolled" not in header.get_attribute("class")


def test_elementos_aparecem_ao_rolar(site):
    page = site.open()
    alvo = page.locator("#servicos .card").first
    assert "is-visible" not in (alvo.get_attribute("class") or "")
    alvo.scroll_into_view_if_needed()
    page.wait_for_function(
        "document.querySelector('#servicos .card').classList.contains('is-visible')",
        timeout=2000,
    )


# ------------------------------------------------------------------ menu
def test_desktop_mostra_menu_e_esconde_hamburguer(site):
    page = site.open(viewport=DESKTOP)
    assert page.locator("#nav a[href='#servicos']").is_visible()
    assert not page.locator("#menuToggle").is_visible()


def _menu_ocupa_a_tela_toda(page):
    return page.evaluate(
        """() => {
            const nav = document.getElementById('nav');
            const r = nav.getBoundingClientRect();
            const fundo = getComputedStyle(nav).backgroundColor;
            const meio = document.elementFromPoint(innerWidth / 2, innerHeight - 40);
            return {
                cobre: Math.round(r.top) === 0 && Math.round(r.height) === innerHeight
                       && Math.round(r.width) === innerWidth,
                fundoSolido: !/rgba\\(.*,\\s*0(\\.\\d+)?\\)$/.test(fundo) && fundo !== 'transparent',
                baixoDaTelaEhMenu: nav.contains(meio) || meio === nav,
            };
        }"""
    )


@pytest.mark.parametrize("rolagem", [0, 800, 2500], ids=["topo", "meio", "fundo"])
def test_menu_do_celular_cobre_a_tela_inteira(site, rolagem):
    """Regressão: depois de rolar, o menu abria preso no header e transparente."""
    page = site.open(viewport=MOBILE, mobile=True)
    scroll_to(page, rolagem)
    page.click("#menuToggle")
    page.wait_for_timeout(500)  # transição de opacidade do menu

    estado = _menu_ocupa_a_tela_toda(page)
    assert estado == {"cobre": True, "fundoSolido": True, "baixoDaTelaEhMenu": True}
    assert page.get_attribute("#menuToggle", "aria-expanded") == "true"
    assert page.evaluate("getComputedStyle(document.body).overflow") == "hidden"


def test_menu_do_celular_fecha_no_x(site):
    page = site.open(viewport=MOBILE, mobile=True)
    page.click("#menuToggle")
    page.wait_for_timeout(450)
    page.click("#menuToggle")
    page.wait_for_timeout(450)
    assert not page.locator("#nav a[href='#sobre']").is_visible()
    assert page.get_attribute("#menuToggle", "aria-expanded") == "false"
    assert page.evaluate("getComputedStyle(document.body).overflow") != "hidden"


def test_link_do_menu_fecha_e_leva_para_a_secao(site):
    page = site.open(viewport=MOBILE, mobile=True)
    scroll_to(page, 1500)
    page.click("#menuToggle")
    page.wait_for_timeout(450)
    page.click("#nav a[href='#galeria']")
    page.wait_for_function(
        "Math.abs(document.getElementById('galeria').getBoundingClientRect().top) < 120",
        timeout=3000,
    )
    assert "is-open" not in page.get_attribute("#nav", "class")


# ------------------------------------------------------------------ FAQ e rodapé
def test_faq_abre_uma_pergunta_por_vez(site):
    page = site.open()
    perguntas = page.locator("#faq summary")
    perguntas.nth(0).scroll_into_view_if_needed()
    perguntas.nth(0).click()
    perguntas.nth(1).click()
    abertas = page.evaluate(
        "[...document.querySelectorAll('#faq details')].map(d => d.open)"
    )
    assert abertas.count(True) == 1 and abertas[1] is True


def test_rodape_mostra_o_ano_atual(site):
    page = site.open()
    ano = page.evaluate("new Date().getFullYear()")
    assert page.inner_text("#ano") == str(ano)


@pytest.mark.parametrize("viewport", [DESKTOP, MOBILE], ids=["desktop", "celular"])
def test_botao_flutuante_do_whatsapp_sempre_visivel(site, viewport):
    page = site.open(viewport=viewport, mobile=viewport is MOBILE)
    botao = page.locator(".wpp-float")
    assert botao.is_visible()
    scroll_to(page, 3000)
    assert botao.is_visible()
    caixa = botao.bounding_box()
    assert caixa["x"] + caixa["width"] <= viewport["width"]
    assert caixa["y"] + caixa["height"] <= viewport["height"]
