"""Testes estáticos: leem o index.html sem abrir navegador (rápidos)."""
import re
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import pytest
from bs4 import Comment

from tests.conftest import ROOT

WHATSAPP = "5534996363947"
MAX_IMAGE_BYTES = 1_000_000  # 1 MB por foto: acima disso pesa no 4G
# Exceções aprovadas: fotos que aparecem grandes e precisam de alta qualidade
IMAGE_BYTES_EXCEPTIONS = {"sobre.JPEG": 5_000_000}


def _local_refs(soup):
    """Todos os arquivos locais referenciados pelo HTML (src/href)."""
    refs = []
    for tag, attr in (("img", "src"), ("script", "src"), ("link", "href")):
        for el in soup.find_all(tag):
            value = el.get(attr)
            if not value:
                continue
            if value.startswith(("http://", "https://", "//", "data:", "#", "mailto:", "tel:")):
                continue
            refs.append(value.split("?")[0].split("#")[0])
    return refs


def _exists_with_exact_case(relative: str) -> bool:
    """Path.exists() ignora maiúsculas no Windows; na Vercel (Linux) não."""
    current = ROOT
    for part in Path(relative).parts:
        if part not in {p.name for p in current.iterdir()}:
            return False
        current = current / part
    return True


# ------------------------------------------------------------------ estrutura e SEO
def test_idioma_titulo_e_meta_tags(soup):
    assert soup.html.get("lang") == "pt-BR"
    assert soup.title and "Thalita" in soup.title.get_text()
    assert soup.find("meta", attrs={"charset": True}) is not None
    viewport = soup.find("meta", attrs={"name": "viewport"})
    assert viewport and "width=device-width" in viewport["content"]
    description = soup.find("meta", attrs={"name": "description"})
    assert description and len(description["content"]) > 50


def test_tem_favicon_com_o_logo(soup):
    icon = soup.find("link", rel=lambda r: r and "icon" in r)
    assert icon is not None, "falta <link rel='icon'>"
    assert icon["href"] == "img/logo.png"


def test_um_unico_h1(soup):
    assert len(soup.find_all("h1")) == 1


def test_ids_sao_unicos(soup):
    ids = [el["id"] for el in soup.find_all(id=True)]
    duplicados = {i for i in ids if ids.count(i) > 1}
    assert not duplicados, f"ids repetidos: {duplicados}"


# ------------------------------------------------------------------ arquivos e links
def test_arquivos_locais_existem_com_maiusculas_exatas(soup):
    faltando = [ref for ref in _local_refs(soup) if not _exists_with_exact_case(ref)]
    assert not faltando, (
        "arquivos referenciados que não existem (ou com maiúsculas/minúsculas "
        f"diferentes, o que quebra na Vercel): {faltando}"
    )


def test_nenhuma_imagem_sobrando_na_pasta_img(soup):
    usadas = {Path(ref).name for ref in _local_refs(soup) if ref.startswith("img/")}
    na_pasta = {p.name for p in (ROOT / "img").iterdir() if p.is_file()}
    sobrando = na_pasta - usadas
    assert not sobrando, f"imagens na pasta img/ que o site não usa: {sorted(sobrando)}"


@pytest.mark.parametrize("image", sorted(p.name for p in (ROOT / "img").iterdir() if p.is_file()))
def test_imagens_leves_para_celular(image):
    size = (ROOT / "img" / image).stat().st_size
    limite = IMAGE_BYTES_EXCEPTIONS.get(image, MAX_IMAGE_BYTES)
    assert size <= limite, (
        f"img/{image} tem {size / 1_000_000:.1f} MB; comprima para até "
        f"{limite / 1_000_000:.0f} MB para carregar rápido no celular"
    )


def test_ancoras_internas_apontam_para_secoes_que_existem(soup):
    ids = {el["id"] for el in soup.find_all(id=True)}
    quebradas = [
        a["href"]
        for a in soup.find_all("a", href=True)
        if a["href"].startswith("#") and len(a["href"]) > 1 and a["href"][1:] not in ids
    ]
    assert not quebradas, f"links internos sem destino: {quebradas}"


def test_menu_tem_todas_as_secoes(soup):
    nav = soup.find(id="nav")
    alvos = {a["href"] for a in nav.find_all("a", href=True) if a["href"].startswith("#")}
    assert alvos == {"#sobre", "#servicos", "#experiencia", "#galeria", "#faq", "#contato"}


def test_links_externos_abrem_em_nova_aba_com_seguranca(soup):
    problemas = []
    for a in soup.find_all("a", href=True):
        if not a["href"].startswith("http"):
            continue
        rel = a.get("rel") or []
        if a.get("target") != "_blank" or "noopener" not in rel:
            problemas.append(a["href"])
    assert not problemas, f"links externos sem target=_blank + rel=noopener: {problemas}"


def test_todos_os_links_de_whatsapp_usam_o_numero_certo(soup):
    links = [a["href"] for a in soup.find_all("a", href=True) if "wa.me" in a["href"]]
    assert len(links) >= 5, "esperava vários botões de WhatsApp no site"
    for href in links:
        assert urlparse(href).path.strip("/") == WHATSAPP, href


def test_mensagens_do_whatsapp_estao_bem_codificadas(soup):
    for a in soup.find_all("a", href=True):
        if "wa.me" not in a["href"] or "?" not in a["href"]:
            continue
        texto = parse_qs(urlparse(a["href"]).query).get("text", [""])[0]
        assert texto.startswith("Olá"), f"mensagem inesperada: {unquote(texto)!r}"


def test_links_de_instagram_tiktok_e_mapa(soup):
    hrefs = {a["href"] for a in soup.find_all("a", href=True)}
    assert "https://www.instagram.com/thalitamacedo.clinic/" in hrefs
    assert any("tiktok.com/@thalita_macedoo" in h for h in hrefs)
    assert any("share.google" in h for h in hrefs), "falta o link de localização"


# ------------------------------------------------------------------ acessibilidade
def test_imagens_tem_alt(soup):
    sem_alt = [img.get("src") for img in soup.find_all("img") if img.get("alt") is None]
    assert not sem_alt, f"imagens sem atributo alt: {sem_alt}"


def test_fotos_de_conteudo_tem_alt_descritivo(soup):
    for img in soup.find_all("img"):
        if "logo__mark" in (img.get("class") or []):
            continue  # o logo é decorativo: o nome já aparece em texto ao lado
        assert len(img["alt"].strip()) >= 5, f"alt muito curto em {img.get('src')}"


def test_botao_do_menu_e_acessivel(soup):
    toggle = soup.find(id="menuToggle")
    assert toggle.name == "button"
    assert toggle.get("aria-label")
    assert toggle.get("aria-expanded") == "false"


def test_botao_flutuante_do_whatsapp_tem_rotulo(soup):
    botao = soup.find("a", class_="wpp-float")
    assert botao is not None and botao.get("aria-label")


# ------------------------------------------------------------------ conteúdo
def test_servicos_oferecidos(soup):
    titulos = [h3.get_text(strip=True) for h3 in soup.select("#servicos .card h3")]
    assert titulos == [
        "Design de Sobrancelhas",
        "Brow Lamination",
        "Extensão de Cílios",
        "Design com Henna ou Tintura",
        "Manutenção",
        "Não sabe qual escolher?",
    ]


def test_lash_lifting_foi_removido(html_text):
    assert not re.search(r"lash\s*lifting", html_text, re.IGNORECASE)


def test_galeria_tem_quatro_fotos_com_legenda(soup):
    itens = soup.select("#galeria .gallery__grid figure")
    assert len(itens) == 4
    for figure in itens:
        assert figure.find("img") and figure.find("figcaption").get_text(strip=True)


def test_antes_e_depois_presente(soup):
    img = soup.select_one(".before-after img")
    assert img is not None and img["src"] == "img/antes-depois.jpg"


def test_faq_tem_perguntas_e_respostas(soup):
    perguntas = soup.select("#faq details")
    assert len(perguntas) >= 4
    for d in perguntas:
        assert d.find("summary").get_text(strip=True)
        assert d.find("p").get_text(strip=True)


def test_sem_comentarios_de_instrucao_esquecidos(soup):
    comentarios = [c.strip() for c in soup.find_all(string=lambda s: isinstance(s, Comment))]
    esquecidos = [c for c in comentarios if re.search(r"substitua|todo|fixme", c, re.IGNORECASE)]
    assert not esquecidos, f"comentários de instrução no HTML: {esquecidos}"


def test_css_e_js_sao_carregados(soup):
    assert soup.find("link", rel="stylesheet", href="style.css")
    assert soup.find("script", src="script.js")
