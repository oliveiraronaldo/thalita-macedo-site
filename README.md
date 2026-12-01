# Thalita Macêdo — Sobrancelhas & Cílios

Landing page de **Thalita Macêdo**, designer de sobrancelhas e cílios em **Ituiutaba-MG**.
Site estático (HTML, CSS e JavaScript puros), sem banco de dados e sem dependências de build.

## Seções

- **Tela de abertura** com a marca animada ao carregar a página
- **Hero** com título animado, CTA para o WhatsApp e retrato com texto circular girando
- **Sobre** a profissional
- **Serviços**: Design de Sobrancelhas, Brow Lamination, Extensão de Cílios (Volume Natural), Design com Henna e Manutenção
- **A experiência** (como funciona o atendimento)
- **Galeria** de resultados e bloco de **Antes & Depois**
- **Dúvidas frequentes** (FAQ)
- **Contato** com WhatsApp, localização e Instagram
- Botão flutuante do WhatsApp

## Estrutura

```
.
├── index.html     # conteúdo da página
├── style.css      # estilos, animações e responsivo
├── script.js      # intro, menu mobile, animações ao rolar e FAQ
├── img/           # logo e fotos
├── tests/         # suíte de testes (pytest + Playwright)
├── requirements-dev.txt
└── pytest.ini
```

## Como rodar localmente

Basta abrir o `index.html` no navegador. Para que tudo funcione como em produção, sirva a pasta com um servidor local:

```bash
python -m http.server 5500
```

e acesse `http://localhost:5500`.

## Como editar

- **Textos**: edite diretamente no `index.html`.
- **Fotos**: substitua os arquivos em `img/` mantendo os mesmos nomes (`hero.jpg`, `sobre.JPEG`, `galeria-1.jpg` … `galeria-4.jpg`, `antes-depois.jpg`, `logo.png`). Os nomes diferenciam maiúsculas de minúsculas na hospedagem.
- **Cores e fontes**: ficam nas variáveis no início do `style.css` (`:root`).
- **WhatsApp**: procure por `wa.me/5534996363947` no `index.html` para trocar o número ou a mensagem.

## Testes

A suíte usa **pytest** + **Playwright** (abre o site num Chromium de verdade). O site em si continua sem dependências: isso é só para desenvolvimento.

**Instalação (uma vez):**

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m playwright install chromium
```

**Rodar todos os testes:**

```bash
.venv\Scripts\python -m pytest
```

Para rodar só os testes rápidos (sem navegador): `.venv\Scripts\python -m pytest -m "not browser"`.
Para ver o navegador funcionando: `.venv\Scripts\python -m pytest --headed --slowmo 300`.

O que é verificado:

- `tests/test_html.py` (estáticos): meta tags e favicon, arquivos referenciados existem com maiúsculas/minúsculas exatas (a Vercel diferencia), fotos sem uso ou pesadas demais, âncoras do menu, links externos seguros, número do WhatsApp em todos os botões, `alt` nas imagens, lista de serviços, galeria, antes & depois, FAQ e comentários esquecidos.
- `tests/test_browser.py` (navegador): sem erros de JavaScript, tela de abertura aparece e some, quem prefere menos animação pula a intro, hero com título/CTA/foto centralizada, todas as imagens carregam, sem rolagem lateral de 320 a 1440 px, header ao rolar, animações ao rolar, menu do celular cobrindo a tela inteira em qualquer ponto da página, menu fechando no X e nos links, FAQ abrindo uma pergunta por vez, ano no rodapé e botão flutuante do WhatsApp.

As fontes do Google são bloqueadas durante os testes, então eles rodam offline. A pasta `tests/` não vai para a Vercel (ver `.vercelignore`).

## Publicação

Por ser um site estático, pode ser publicado gratuitamente no **GitHub Pages**, **Netlify** ou **Vercel**, apontando para a raiz do repositório.

## Contato

- Instagram: [@thalitamacedo.clinic](https://www.instagram.com/thalitamacedo.clinic/)
- WhatsApp: [(34) 99636-3947](https://wa.me/5534996363947)
