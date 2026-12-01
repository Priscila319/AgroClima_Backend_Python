#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Gera relatorio-nuvem-agroclima.pdf (ABNT NBR 14724).

Uso: python3 docs/relatorio/gerar_relatorio.py
Requer apenas reportlab (pip install reportlab).
"""
from __future__ import annotations

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase.pdfmetrics import registerFontFamily

_MPL_FONTS = "/usr/local/lib/python3.11/dist-packages/matplotlib/mpl-data/fonts/ttf"
pdfmetrics.registerFont(TTFont("Serif", f"{_MPL_FONTS}/DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Bold", f"{_MPL_FONTS}/DejaVuSerif-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Italic", f"{_MPL_FONTS}/DejaVuSerif-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Serif-BoldItalic", f"{_MPL_FONTS}/DejaVuSerif-BoldItalic.ttf"))
pdfmetrics.registerFont(TTFont("Mono", f"{_MPL_FONTS}/DejaVuSansMono.ttf"))
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus.tableofcontents import TableOfContents

# ---------------- ABNT: A4, margens superior/esquerda 3 cm, inferior/direita 2 cm ----------------
PAGE_W, PAGE_H = A4
ML, MR, MT, MB = 3 * cm, 2 * cm, 3 * cm, 2 * cm

INK = colors.HexColor("#1e293b")
ACCENT = colors.HexColor("#0f766e")
ACCENT_DARK = colors.HexColor("#065f46")
MUTED = colors.HexColor("#64748b")
LINE = colors.HexColor("#cbd5e1")
SOFT = colors.HexColor("#f1f5f9")
SOFT2 = colors.HexColor("#e2e8f0")
HEADER_BG = colors.HexColor("#1e293b")
ROW_ALT = colors.HexColor("#f8fafc")
WARN_BG = colors.HexColor("#fefce8")
WARN_BORDER = colors.HexColor("#ca8a04")

registerFontFamily("Serif", normal="Serif", bold="Serif-Bold", italic="Serif-Italic", boldItalic="Serif-BoldItalic")


def S(name, **kw):
    base = dict(fontName="Serif", fontSize=12, leading=19, textColor=INK, alignment=TA_JUSTIFY)
    base.update(kw)
    return ParagraphStyle(name, **base)


style_body = S("Body", firstLineIndent=36, spaceAfter=6)
style_body_noindent = S("BodyNoIndent", firstLineIndent=0, spaceAfter=6)
style_bullet = S("Bullet", firstLineIndent=0, leftIndent=28, bulletIndent=10, spaceAfter=3)
style_cell = S("Cell", fontSize=9, leading=12, firstLineIndent=0, alignment=TA_LEFT, spaceAfter=0)
style_cell_b = S("CellB", fontSize=9, leading=12, firstLineIndent=0, alignment=TA_LEFT, spaceAfter=0, fontName="Serif-Bold")
style_cell_head = S("CellHead", fontSize=9, leading=12, firstLineIndent=0, alignment=TA_LEFT, spaceAfter=0, fontName="Serif-Bold", textColor=colors.white)
style_caption = S("Caption", fontSize=10, leading=14, alignment=TA_CENTER, firstLineIndent=0, textColor=MUTED, spaceAfter=14, spaceBefore=4)
style_h1 = S("H1", fontName="Serif-Bold", fontSize=13, leading=18, spaceBefore=20, spaceAfter=8, firstLineIndent=0, alignment=TA_LEFT, textColor=INK)
style_h2 = S("H2", fontName="Serif-Bold", fontSize=12, leading=16, spaceBefore=12, spaceAfter=6, firstLineIndent=0, alignment=TA_LEFT)
style_note = S("Note", fontSize=10.5, leading=15, firstLineIndent=0, spaceAfter=6)
style_code = ParagraphStyle("Code", fontName="Mono", fontSize=8.2, leading=11, backColor=SOFT,
                            borderColor=LINE, borderWidth=0.6, borderPadding=6, textColor=INK,
                            leftIndent=8, rightIndent=8, spaceBefore=6, spaceAfter=10)
style_resumo = S("Resumo", firstLineIndent=36, spaceAfter=6)


class ReportDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        super().__init__(filename, pagesize=A4, leftMargin=ML, rightMargin=MR, topMargin=MT, bottomMargin=MB,
                         title="AgroClima Cloud — Relatório técnico (Computação em Nuvem)",
                         author="Equipe AgroClima")
        frame_cover = Frame(ML, MB, PAGE_W - ML - MR, PAGE_H - MT - MB, id="cover")
        frame_body = Frame(ML, MB, PAGE_W - ML - MR, PAGE_H - MT - MB, id="body")
        self.addPageTemplates([
            PageTemplate(id="Cover", frames=[frame_cover], onPage=draw_cover_page),
            PageTemplate(id="Body", frames=[frame_body], onPage=draw_body_page),
        ])

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph):
            st = flowable.style.name
            if st in ("H1", "H2"):
                text = flowable.getPlainText()
                level = 0 if st == "H1" else 1
                key = f"sec-{abs(hash(text))}"
                self.canv.bookmarkPage(key)
                self.canv.addOutlineEntry(text, key, level=level, closed=(level == 0))
                self.notify("TOCEntry", (level, text, self.page, key))


def draw_cover_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(ACCENT)
    canvas.setLineWidth(2.4)
    canvas.line(ML, PAGE_H - 4.2 * cm, PAGE_W - MR, PAGE_H - 4.2 * cm)
    canvas.line(ML, 4.6 * cm, PAGE_W - MR, 4.6 * cm)
    canvas.restoreState()


def draw_body_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(ML, PAGE_H - 1.9 * cm, PAGE_W - MR, PAGE_H - 1.9 * cm)
    canvas.setFont("Serif-Italic", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(ML, PAGE_H - 1.72 * cm, "AgroClima Cloud — Relatório técnico")
    canvas.drawRightString(PAGE_W - MR, PAGE_H - 1.72 * cm, "Computação em Nuvem")
    canvas.setStrokeColor(LINE)
    canvas.line(ML, 1.55 * cm, PAGE_W - MR, 1.55 * cm)
    canvas.setFont("Serif", 9)
    canvas.drawCentredString(PAGE_W / 2, 1.15 * cm, str(doc.page))
    canvas.restoreState()


def P(text, style=style_body):
    return Paragraph(text, style)


def bullets(items):
    return [Paragraph(f"• {i}", style_bullet) for i in items]


def data_table(headers, rows, col_widths, header_bg=HEADER_BG, repeat=1):
    data = [[Paragraph(h, style_cell_head) for h in headers]]
    for r in rows:
        data.append([Paragraph(str(c), style_cell) for c in r])
    t = Table(data, colWidths=col_widths, repeatRows=repeat, hAlign="LEFT")
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    for i in range(1, len(data)):
        if i % 2 == 0:
            cmds.append(("BACKGROUND", (0, i), (-1, i), ROW_ALT))
    t.setStyle(TableStyle(cmds))
    return t


def note_box(text, bg=WARN_BG, border=WARN_BORDER):
    t = Table([[Paragraph(text, style_note)]], colWidths=[PAGE_W - ML - MR])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 1.0, border),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
    ]))
    return t


def h1(text):
    return Paragraph(text, style_h1)


def h2(text):
    return Paragraph(text, style_h2)


story = []

# ================= CAPA =================
story.append(Spacer(1, 1.6 * cm))
story.append(P("AGROCLIMA CLOUD", S("CapaTitle", fontName="Serif-Bold", fontSize=30, leading=36, alignment=TA_CENTER, textColor=ACCENT_DARK, firstLineIndent=0, spaceAfter=10)))
story.append(P("Sistema de monitoramento e análise climática<br/>para a exportação de uvas", S("CapaSub", fontSize=15, leading=20, alignment=TA_CENTER, firstLineIndent=0, textColor=INK, spaceAfter=2)))
story.append(Spacer(1, 1.5 * cm))
story.append(P("RELATÓRIO TÉCNICO", S("CapaDoc", fontName="Serif-Bold", fontSize=17, leading=22, alignment=TA_CENTER, textColor=INK, firstLineIndent=0, spaceAfter=18)))
story.append(P("Arquitetura, deploy e operação do sistema publicado em nuvem", S("CapaDocSub", fontSize=12, alignment=TA_CENTER, firstLineIndent=0, textColor=MUTED)))
story.append(Spacer(1, 2.6 * cm))
story.append(P("Projeto Integrador — Computação em Nuvem<br/>Avaliação da 2ª unidade", S("CapaMid", fontSize=13, leading=19, alignment=TA_CENTER, firstLineIndent=0, spaceAfter=20)))
story.append(P("Professor: Ronierison Maciel", S("CapaInfo", fontSize=12, alignment=TA_CENTER, firstLineIndent=0, spaceAfter=6)))
story.append(P("Equipe AgroClima<br/><i>[Instituição de ensino e nome completo dos integrantes: a preencher pela equipe]</i>",
               S("CapaInfo2", fontSize=12, leading=17, alignment=TA_CENTER, firstLineIndent=0, spaceAfter=6)))
story.append(Spacer(1, 1.2 * cm))
story.append(P("Dezembro de 2026", S("CapaDate", fontSize=12, alignment=TA_CENTER, firstLineIndent=0)))
story.append(NextPageTemplate("Body"))
story.append(PageBreak())

# ================= RESUMO / ABSTRACT =================
story.append(P("RESUMO", S("H1Plain", fontName="Serif-Bold", fontSize=13, leading=18, firstLineIndent=0, spaceBefore=6, spaceAfter=10)))
story.append(P(
    "Este relatório documenta a publicação em nuvem do AgroClima, sistema de monitoramento e análise climática para exportação de uvas composto por uma SPA (frontend), uma API de domínio (Spring Boot), uma API analítica (FastAPI) e um MySQL 8 gerenciado. "
    "Descrevem-se a arquitetura e o modelo de implantação (nuvem pública, multicloud), o pipeline de CI/CD (GitHub Actions), a infraestrutura como código (render.yaml), o deploy automático a partir da branch principal, a gestão de segredos e backups, o monitoramento (verificação de saúde) e a estimativa de custos em dois cenários (uso atual e dez vezes mais usuários). "
    "O sistema está acessível publicamente em https://agroclimacloud.netlify.app, com as APIs em subdomínios do Render.",
    style_resumo),
)
story.append(P("Palavras-chave: computação em nuvem. DevOps. CI/CD. PaaS. Arquitetura multicloud.", S("Kw", firstLineIndent=0, spaceAfter=24)))
story.append(P("ABSTRACT", S("H1Plain2", fontName="Serif-Bold", fontSize=13, leading=18, firstLineIndent=0, spaceBefore=6, spaceAfter=10)))
story.append(P(
    "This report documents the cloud deployment of AgroClima, a grape-export climate monitoring and analytics system comprising a single-page application, a domain API (Spring Boot), an analytics API (FastAPI) and a managed MySQL 8 database. "
    "It covers the architecture and deployment model (public cloud, multicloud), the CI/CD pipeline (GitHub Actions), infrastructure as code (render.yaml), automated deployment from the main branch, secrets and backup management, monitoring (health checks) and cost estimates for two scenarios. "
    "The system is publicly available at https://agroclimacloud.netlify.app.",
    style_resumo),
)
story.append(P("Keywords: cloud computing. DevOps. CI/CD. PaaS. Multicloud architecture.", S("Kw2", firstLineIndent=0, spaceAfter=12)))
story.append(PageBreak())

# ================= SUMÁRIO =================
story.append(P("SUMÁRIO", S("H1Plain3", fontName="Serif-Bold", fontSize=13, leading=18, firstLineIndent=0, spaceBefore=6, spaceAfter=12)))
toc = TableOfContents(dotsMinLevel=0)
toc.levelStyles = [
    ParagraphStyle("TOC0", fontName="Serif-Bold", fontSize=9.5, leading=12.6, leftIndent=0, firstLineIndent=0, spaceBefore=1.5),
    ParagraphStyle("TOC1", fontName="Serif", fontSize=9, leading=11.8, leftIndent=16, firstLineIndent=0),
]
story.append(toc)

print("parte 1 montada:", len(story), "elementos")

# ================= 1. ARQUITETURA =================
story.append(h1("1 ARQUITETURA"))
story.append(h2("1.1 Visão geral"))
story.append(P(
    "O AgroClima é um sistema de monitoramento e análise climática para a exportação de uvas de mesa do Vale do São Francisco. "
    "Ele é composto por três aplicações e um banco de dados, mais a integração com a ThingSpeak (fonte das leituras de temperatura e umidade):",
))
story.extend(bullets([
    "<b>Frontend (SPA)</b> — interface web em HTML/CSS/JavaScript com Vite, servida pela Netlify como site estático;",
    "<b>API de domínio (Java)</b> — Spring Boot com JWT, RBAC, usuários, plantações, variedades, auditoria e integração com ThingSpeak;",
    "<b>API analítica (Python)</b> — FastAPI com indicadores de exportação (graus-dia, risco de míldio/oídio, janela de colheita), alertas e previsão estatística/ML;",
    "<b>MySQL 8 gerenciado</b> — persistência da API Java, hospedado no Railway (somente a API Java acessa o banco; o Python não abre conexão com ele).",
]))
story.append(P(
    "O navegador carrega a SPA do Netlify e chama as APIs diretamente no Render (HTTPS, CORS explícito para a origem da Netlify). "
    "A API Python valida o token do usuário junto à API Java (<font face='Mono' size=9>GET /api/auth/me</font>) e busca as leituras por HTTP, apresentando-se com uma chave de serviço (<font face='Mono' size=9>X-Internal-Api-Key</font>). "
    "A API Java faz <i>polling</i> do canal da ThingSpeak a cada 5 minutos e persiste as leituras no MySQL. Toda a comunicação entre os componentes usa TLS; os certificados são gerenciados pelos provedores.",
))
from pathlib import Path
DIAGRAM = Path(__file__).resolve().parents[2] / "docs" / "diagrama-arquitetura-nuvem.png"
story.append(Image(str(DIAGRAM), width=16 * cm, height=8.93 * cm))
story.append(P("Figura 1 — Arquitetura na nuvem do AgroClima (fluxos de usuário, serviço e deploy)", style_caption))

story.append(h2("1.2 Serviços utilizados e modelo de serviço de cada um"))
story.append(P(
    "As definições de IaaS, PaaS e SaaS seguem o NIST SP 800-145: no IaaS o consumidor gerencia sistema operacional, rede e aplicações; "
    "no PaaS o provedor gerencia infraestrutura e <i>runtime</i> e o consumidor entrega apenas sua aplicação; no SaaS o consumidor usa a aplicação pronta. "
    "O AgroClima não utiliza IaaS: nenhuma máquina virtual é administrada pelo time.",
))
story.append(data_table(
    ["Componente", "Serviço (provedor)", "Modelo", "Justificativa"],
    [
        ["Frontend (SPA)", "Netlify — build a partir do Git, CDN global, TLS automático", "PaaS",
         "Sem servidor para administrar; o provedor publica e distribui os arquivos estáticos. Não é IaaS (nada de VM/SO) nem SaaS (o código é nosso)."],
        ["API analítica (Python)", "Render Web Service (Docker, free tier)", "PaaS",
         "O Render gerencia host, <i>runtime</i>, TLS, health check e reinício do contêiner; o time entrega apenas o Dockerfile."],
        ["API de domínio (Java)", "Render Web Service (Docker, free tier)", "PaaS",
         "Mesma justificativa: plataforma gerenciada de execução; escalonamento vertical por troca de plano, sem gerenciar SO."],
        ["Banco de dados", "MySQL 8 no Railway (serviço de banco gerenciado)", "PaaS (DBaaS)",
         "Banco como serviço gerenciado (subtipo de PaaS): sem instalação, <i>patching</i> ou administração de servidor. O Render não oferece MySQL gerenciado — só PostgreSQL — por isso a escolha do Railway."],
        ["Fonte climática", "ThingSpeak (canal 3499301)", "SaaS",
         "Aplicação/API prontas consumidas por HTTPS; nenhum coletor ou broker mantido pelo time."],
        ["CI/CD e repositório", "GitHub + GitHub Actions", "SaaS",
         "Repositórios, Actions, segredos e histórico de execuções como serviço gerenciado."],
        ["Armaz. de objetos", "Não utilizado", "—",
         "O sistema não recebe <i>upload</i> de arquivos; CSVs de dados ficam no repositório e exports são gerados em memória. Sem objeto, não há serviço de objetos a provisionar."],
    ],
    [2.6 * cm, 4.6 * cm, 1.9 * cm, 6.9 * cm],
))
story.append(P("Quadro 1 — Classificação dos componentes por modelo de serviço (e ausência de IaaS)", style_caption))

story.append(h2("1.3 Modelo de implantação"))
story.append(P(
    "<b>Nuvem pública, implantação multicloud</b> (Netlify + Render + Railway + ThingSpeak). Todos os componentes executam em nuvens públicas multi-inquilino dos respectivos provedores; não há nuvem privada nem híbrida. "
    "A composição multicloud foi adotada porque: (i) aproveita os planos gratuitos complementares de quatro provedores, mantendo o custo em torno de US$ 5/mês (Seção 5); "
    "(ii) cada serviço é especializado no seu papel — CDN e hospedagem estática na Netlify, PaaS de contêineres no Render, MySQL gerenciado no Railway — sem que um provedor decepcione o outro em nenhum desses papéis; "
    "(iii) não há dado regulado que exija nuvem privada, controle físico de <i>hardware</i> ou enclave dedicado; e (iv) a portabilidade é preservada: as APIs são contêineres Docker e o frontend é estático, portanto o mesmo artefato roda localmente (Docker Compose) ou em qualquer PaaS.",
))
story.append(P(
    "O principal <i>trade-off</i> é a dependência coordenada de quatro provedores (quatro painéis, quatro modelos de cobrança, quatro pontos de falha) e a latência extra entre Render e Railway, que estão em regiões distintas. "
    "Uma alternativa <i>single-cloud</i> — tudo no Render, com o MySQL migrado para o PostgreSQL gerenciado — eliminaria a coordenação entre provedores ao custo de uma migração de banco (Flyway + Hibernate, dialect, tipos) sem ganho funcional para o usuário final. "
    "A decisão foi manter a arquitetura atual e tratar a migração como evolução possível (Seção 6).",
))

story.append(h2("1.4 Decisões estruturais"))
story.extend(bullets([
    "<b>TLS em tudo:</b> certificados gerenciados pelo Netlify (Let’s Encrypt), pelo Render (TLS automático nos *.onrender.com) e pelo Railway; HSTS no Netlify via netlify.toml;",
    "<b>Nenhuma IaaS:</b> não há VM, storage de bloco ou rede virtual administrada; a única “máquina” é o contêiner gerenciado;",
    "<b>Stateless nas APIs:</b> sessão via JWT (sem sticky sessions), estado persistente apenas no MySQL; a única escrita local (`MODEL_STORAGE_DIR`) é tratada na Seção 4 como ponto de atenção;",
    "<b>Porta e bind:</b> o Render injeta PORT; o Spring lê ${PORT:8080} e o SERVER_ADDRESS=0.0.0.0 no ambiente de produção (127.0.0.1 apenas localmente); o Uvicorn sobe com --host 0.0.0.0 --proxy-headers;",
    "<b>Same-origin local, cross-origin em produção:</b> em desenvolvimento o Vite faz proxy de /api/java e /api/python (sem CORS); em produção o SPA chama as APIs diretamente, e ambas liberam exatamente a origem https://agroclimacloud.netlify.app (sem wildcard).",
]))

# ================= 2. DEPLOY E CI/CD =================
story.append(h1("2 DEPLOY E CI/CD"))
story.append(h2("2.1 Versionamento e estratégia de branches"))
story.append(P(
    "Todo o trabalho está no GitHub, nos três repositórios do PI (frontend, backend Java, backend Python — este último público e usado como referência de infraestrutura/documentação). "
    "A branch principal é a <b>main</b>: é ela que vai para produção e a partir dela partem todas as branches de trabalho, com Pull Requests pequenos e commits descritivos. "
    "O histórico de Actions não é apagado e nenhuma credencial foi versionada (varredura do working tree e do histórico por padrões de segredo não encontrou ocorrências; ver Seção 3.4). "
    "O professor (usuário 0x03c1) tem acesso de leitura, pois os repositórios são públicos; nenhuma credencial de escrita é compartilhada.",
))

story.append(h2("2.2 Pipeline de integração contínua (GitHub Actions)"))
story.append(P(
    "O workflow <font face='Mono' size=9>CI</font> (<font face='Mono' size=9>.github/workflows/ci.yml</font>) roda a cada push em qualquer branch e em todo Pull Request — atendendo ao requisito de verificação contínua, não apenas na main:",
))
story.append(data_table(
    ["Etapa", "Comando / ação", "Finalidade"],
    [
        ["Checkout", "actions/checkout@v4", "código exato do commit/PR"],
        ["Python 3.11 e 3.12 (matrix)", "actions/setup-python@v5 + cache pip", "garantir compatibilidade nas duas versões"],
        ["Instalação", "pip install -r requirements-dev.txt", "dependências pinadas por faixas (>=,<)"],
        ["Lint", "ruff check .", "estilo e erros comuns"],
        ["Tipos", "mypy", "tipagem estática (disallow_untyped_defs)"],
        ["Testes", "pytest -q (189 testes)", "regressão funcional"],
        ["Build Docker", "docker build", "imagem de produção reproduzível"],
        ["Smoke test", "container no ar + curl /health", "o processo sobe e responde"],
    ],
    [4.2 * cm, 5.6 * cm, 6.2 * cm],
))
story.append(P("Quadro 2 — Etapas do pipeline de CI (execuções visíveis na aba Actions dos repositórios)", style_caption))

story.append(h2("2.3 Deploy automático a partir da branch principal"))
story.append(P(
    "O deploy é 100% automático a partir da main; nenhum deploy manual (upload de arquivos ou cliques no painel) é necessário ou utilizado. Há dois mecanismos, e o repositório está configurado para o A:",
))
story.extend(bullets([
    "<b>A — Auto-Deploy do Render (ativo):</b> o Blueprint <font face='Mono' size=9>render.yaml</font> declara <font face='Mono' size=9>autoDeploy: true</font>; o Render monitora a branch main e inicia o build a cada push nela. O Netlify faz o mesmo para o frontend (build on push).",
    "<b>B — Deploy gated pelo CI (disponível):</b> o workflow <font face='Mono' size=9>Deploy (Render)</font> dispara somente quando o workflow CI termina com sucesso na main (evento <font face='Mono' size=9>workflow_run</font>) e faz POST no Deploy Hook do Render. Exige desligar o Auto-Deploy e configurar o segredo <font face='Mono' size=9>RENDER_DEPLOY_HOOK_URL</font> — assim o deploy nunca acontece com o CI vermelho.",
]))
story.append(P(
    "Um push na main percorre o caminho completo: Actions (CI) → Render (build + health check em /health) → tráfego de produção. O tempo típico observado é de 2 a 5 minutos no Render (plano free, build Docker) e de 1 a 2 minutos na Netlify.",
))

story.append(h2("2.4 Infraestrutura como código"))
story.append(P(
    "A infraestrutura está descrita e versionada no repositório — o arquivo de configuração do próprio provedor, admitido pelo enunciado (render.yaml). Trecho do Blueprint do serviço Python:",
))
story.append(Preformatted(
    "services:\n"
    "  - type: web\n"
    "    name: agroclima-backend-python\n"
    "    runtime: docker\n"
    "    plan: free\n"
    "    branch: main\n"
    "    dockerfilePath: ./Dockerfile\n"
    "    healthCheckPath: /health\n"
    "    autoDeploy: true\n"
    "    envVars:\n"
    "      - { key: APP_ENV, value: production }\n"
    "      - { key: JAVA_API_URL, value: https://agroclima-backend-java-1.onrender.com }\n"
    "      - { key: CORS_ALLOWED_ORIGINS, value: https://agroclimacloud.netlify.app }\n"
    "      - { key: INTERNAL_API_KEY, sync: false }   # segredo: pedido no Blueprint",
    style_code))
story.append(P(
    "O Blueprint torna o estado desejado declarativo e reproduzível: <font face='Mono' size=9>healthCheckPath</font> faz o Render reiniciar a instância se /health falhar; <font face='Mono' size=9>sync: false</font> garante que o segredo nunca entre no Git; o restante (runtime, plano, branch, variáveis não secretas) fica versionado e auditável. "
    "Os equivalentes estão prontos em <font face='Mono' size=9>docs/entrega/</font> deste repositório: <font face='Mono' size=9>java/render.yaml</font> (Blueprint da API Java com healthCheckPath <font face='Mono' size=9>/actuator/health</font> e SEED_CLIMATE_ENABLED=false) e <font face='Mono' size=9>frontend/netlify.toml</font> (build, publish, Node 22, cabeçalhos de segurança). "
    "O MySQL do Railway foi provisionado pelo painel (o Railway não oferece Blueprint gratuito); sua configuração está documentada em <font face='Mono' size=9>docs/entrega/INSTRUCOES-ENTREGA.md</font>, incluindo o comando de dump e a política de retenção.",
))

story.append(h2("2.5 Separação de ambientes"))
story.append(data_table(
    ["Aspecto", "Desenvolvimento (local)", "Produção"],
    [
        ["Configuração", "arquivo .env copiado de .env.example (git-ignored)", "variáveis do painel do Render/Railway/Netlify + GitHub Secrets"],
        ["APP_ENV", "development (origens locais implícitas)", "production (exige CORS_ALLOWED_ORIGINS explícito; recusa origens locais)"],
        ["Portas", "localhost:8000/8080/5173", "HTTPS gerenciado pelo provedor (443)"],
        ["Doc", "Swagger /docs habilitado", "Swagger/openapi restrito (SWAGGER_ENABLED=false na Java; Python serve /docs mas sem escrita)"],
        ["Seed de demo (Java)", "SEED_CLIMATE_ENABLED=true (opcional)", "SEED_CLIMATE_ENABLED=false (obrigatório)"],
        ["Banco", "MySQL local (schema agroclima)", "MySQL 8 gerenciado no Railway (TLS obrigatório)"],
        ["Segredos", "valores descartáveis locais", "chaves reais, distintas por ambiente e rotacionáveis"],
    ],
    [3.1 * cm, 6.0 * cm, 6.9 * cm],
))
story.append(P("Quadro 3 — Separação desenvolvimento x produção por variáveis de ambiente", style_caption))

story.append(h2("2.6 Onde ver as execuções"))
story.extend(bullets([
    "GitHub → aba <b>Actions</b> de cada repositório (CI em todo push/PR; Monitoramento a cada 30 min) — histórico preservado;",
    "Render → serviço → <b>Events</b> (deploys) e <b>Logs</b> (runtime, com [request_id] por linha);",
    "Netlify → site → <b>Deploys</b> (builds e publicação por commit);",
    "Badge do CI no topo do README e links diretos no README (seção Deploy na nuvem).",
]))

# ================= 3. DADOS E SEGURANÇA =================
story.append(h1("3 DADOS E SEGURANÇA"))

story.append(h2("3.1 Banco de dados gerenciado"))
story.append(P(
    "A persistência é feita em <b>MySQL 8 gerenciado no Railway</b> (DBaaS, subtipo de PaaS): o Railway provisiona a instância, expõe as credenciais e a rede, e o time não administra o servidor de banco (nem SO, nem <i>patches</i>, nem réplicas). "
    "A conexão usa TLS (<font face='Mono' size=9>sslMode=REQUIRED</font>) e um pool de conexões HikariCP (<font face='Mono' size=9>DATABASE_POOL_SIZE=12</font>). "
    "Somente a API Java acessa o banco; a API Python nunca recebe URL, usuário ou senha — ela obtém os dados via HTTP com a chave de serviço.",
))
story.extend(bullets([
    "<b>Schema versionado:</b> Flyway aplica a migração V1__create_agroclima_schema.sql no primeiro boot (tabelas app_user, plantation, climate_reading, audit_event etc., papéis/permissões e as cinco variedades de uva).",
    "<b>Validação:</b> em produção o Hibernate apenas valida o schema (SPRING_JPA_HIBERNATE_DDL_AUTO=validate no Blueprint do Java). Atenção: o application.yml do repositório tem ddl-auto=update por conveniência local — a variável de ambiente sobrescreve em produção (relaxed binding do Spring Boot).",
    "<b>Integridade e idempotência:</b> a coleta do ThingSpeak usa upsert por entry_id; o seed de demonstração é idempotente (faixa de entry_id 9000001+) e desligado em produção.",
]))

story.append(h2("3.2 Armazenamento de objetos"))
story.append(P(
    "O sistema não recebe <i>upload</i> de arquivos de usuários; portanto nenhum serviço de armazenamento de objetos é utilizado hoje. Os CSVs de apoio (preço de uva, produção de 2025) ficam versionados em <font face='Mono' size=9>data/</font>, e os exports para o usuário (indicador de exportação, relatórios) são gerados em memória e devolvidos como resposta HTTP — nada é persistido como objeto. "
    "Se a funcionalidade evoluir (fotos de plantação, laudos de laboratório), o alvo natural será um bucket S3/R2 (ou Render Disk pago montado em /var/data), com URLs assinadas e retenção definida.",
))

story.append(h2("3.3 Backups"))
story.append(P("Os backups combinam as três camadas abaixo; a restauração do schema não substitui o dump dos dados:"))
story.append(data_table(
    ["Camada", "Mecanismo", "Frequência / retenção"],
    [
        ["Schema", "Flyway (migrations versionadas no Git)", "a cada deploy; recriável a qualquer momento"],
        ["Snapshot do Railway", "backups/snapshots do próprio Railway pelo painel (conforme o plano contratado)", "diário no provedor; retenção conforme plano"],
        ["Dump lógico", "scripts/backup_mysql.sh — mysqldump --single-transaction (sem lock, InnoDB) + gzip, permissões 700/600", "diário recomendado (cron); retenção 14 dias (RETENTION_DAYS)"],
    ],
    [2.9 * cm, 8.4 * cm, 4.7 * cm],
))
story.append(P("Quadro 4 — Estratégia de backup em três camadas", style_caption))
story.extend(bullets([
    "<b>Restore:</b> criar instância limpa → Flyway recria as tabelas → gunzip -c dump.sql.gz | mysql -h ... — procedimento documentado no cabeçalho do script e testado em MySQL local pela equipe;",
    "<b>RPO/RTO aproximados:</b> RPO de 24 h (dump diário) e RTO de ~1 h (restore manual), aceitáveis para o porte atual; meta de evolução: PITR gerenciado;",
    "<b>Dados sensíveis:</b> o dump contém e-mails e plantações (telefones são gravados cifrados com AES-256-GCM). Os arquivos nunca entram no Git (.gitignore cobre .sql/.sql.gz por convenção da equipe) e o diretório de destino usa permissão 700.",
]))

story.append(h2("3.4 Gestão de segredos"))
story.append(P(
    "Nenhum segredo está no repositório (nem no histórico). O inventário completo de segredos e seus locais autorizados:",
))
story.append(data_table(
    ["Segredo", "Onde vive", "Quem usa"],
    [
        ["INTERNAL_API_KEY (≥32 chars)", "variáveis do Render (Python e Java — mesmo valor, par de serviço)", "Python → Java (service-to-service)"],
        ["JWT_SECRET", "variáveis do Render (Java)", "assinatura/validação dos tokens de sessão"],
        ["FIELD_ENCRYPTION_KEY (Base64 32B)", "variáveis do Render (Java)", "AES-256-GCM dos telefones no banco"],
        ["DATABASE_URL / DATABASE_USER / DATABASE_PASSWORD", "variáveis do Render (Java) — origem: Railway", "conexão JDBC + TLS"],
        ["THINGSPEAK_READ_API_KEY", "variáveis do Render (Java)", "leitura do canal (dado público, ainda assim tratado como segredo)"],
        ["INITIAL_ADMIN_PASSWORD", "variáveis do Render (Java)", "bootstrap do primeiro Administrador (troca no 1º login)"],
        ["RENDER_DEPLOY_HOOK_URL", "GitHub Secrets (opcional, mecanismo B)", "workflow Deploy (Render)"],
    ],
    [5.6 * cm, 6.2 * cm, 4.2 * cm],
))
story.append(P("Quadro 5 — Inventário de segredos e locais autorizados", style_caption))
story.extend(bullets([
    "O .env.example documenta apenas os nomes das variáveis (sem valores) — conferido no repositório;",
    "GitHub Secrets são expostos apenas aos workflows que os referenciam; o CI de build/testes não usa nenhum segredo de produção;",
    "rotação: a chave comprometida deve ser revogada/rotacionada na hora no provedor — apagar o commit não desfaz o vazamento; nenhuma chave real foi encontrada na varredura do working tree e do histórico;",
    "logs nunca imprimem segredos (a chave interna é SecretStr no Python; o Java não loga a chave).",
]))

story.append(h2("3.5 Menor privilégio e controle de acesso"))
story.extend(bullets([
    "<b>Autenticação:</b> JWT stateless (TTL 60 min), senhas com BCrypt; contas podem ser desativadas e perdem acesso imediatamente; bloqueio temporário após falhas consecutivas de login;",
    "<b>Autorização (RBAC):</b> permissões finas verificadas no servidor pela API Java — users.manage (gestão de contas, exclusiva do admin), rbac.manage, settings.manage, logs.read, models.manage, plantations.manage/read.all, analytics.view etc.; escopo por dono nas plantações;",
    "<b>Serviço-a-serviço:</b> a API Python tem apenas a chave interna; ela não tem credencial de banco nem permissão de administração; a chave interna não é aceita como credencial de usuário;",
    "<b>Banco:</b> recomendação de usuário de aplicação com privilégios apenas no schema agroclima (em vez do root do Railway); se o root for usado no free tier, documentar como dívida técnica;",
    "<b>Endpoint internos:</b> /api/internal/** exige X-Internal-Api-Key; /actuator/health expõe somente o status; Swagger desligado em produção (SWAGGER_ENABLED=false);",
    "<b>CORS:</b> origens explícitas sem wildcard; em produção, somente https://agroclimacloud.netlify.app;",
    "<b>Contêineres:</b> rodam como usuários não-root (uid 10001 no Java, 10002 no Python), com imagem slim e sem toolchain de build.",
]))

story.append(h2("3.6 Dados pessoais e LGPD"))
story.append(P(
    "O sistema trata dados de usuários (nome, e-mail, telefone cifrado, perfil: admin/analista/produtor) e dados operacionais de plantação (talhão, variedade, datas, localização aproximada). "
    "Não há dados de saúde, crianças ou sensíveis na acepção do Art. 5º, II, da LGPD (art. 11); o telefone é criptografado em repouso. "
    "Base legal: execução de contrato/legítimo interesse (monitoramento agronômico contratado pelo produtor). "
    "Pendências honestas: endpoint de exclusão/anonimização de conta e registro de consentimento/política de privacidade em 1 clique — listados na Seção 6 como próximos passos.",
))

# ================= 4. MONITORAMENTO E ESCALABILIDADE =================
story.append(h1("4 MONITORAMENTO E ESCALABILIDADE"))

story.append(h2("4.1 O que é monitorado e como"))
story.append(data_table(
    ["Verificação", "Alvo", "Onde ver / quem alerta"],
    [
        ["Liveness (Python)", "GET /health — processo de pé; não toca em dependências", "público; usado pelo healthCheckPath do Render e pelo workflow de uptime"],
        ["Readiness (Python)", "GET /ready — chave interna configurada + API Java respondendo (<500)", "503 com {checks:{internalKey,javaApi}} quando degradado; para diagnóstico manual"],
        ["Liveness/readiness (Java)", "GET /actuator/health (probes)", "usado pelo healthCheckPath do serviço Java; exposição limitada a health,info"],
        ["Logs com correlação", "cada resposta traz X-Request-ID; as linhas de log carregam [request_id]", "Render → Logs; busca direta pelo id reportado pelo usuário"],
        ["Alerta externo (workflow)", "Monitoramento (uptime): frontend + /health Python + /actuator/health Java a cada 30 min", "execução vermelha no Actions notifica os watchers do repositório (e-mail)"],
        ["Eventos de deploy", "builds e publicações", "Render (Events) e Netlify (Deploys) — auditoria de “o que subiu, quando, por qual commit”"],
    ],
    [3.6 * cm, 6.6 * cm, 5.8 * cm],
))
story.append(P("Quadro 6 — Verificações de saúde e alertas", style_caption))
story.append(P(
    "Um alerta por e-mail externo (UptimeRobot apontando para /health, ou Better Stack) é o próximo passo recomendado para não depender do e-mail de falha do GitHub (Seção 6); o custo é zero no plano gratuito.",
))

story.append(h2("4.2 Como acessar os logs em produção"))
story.extend(bullets([
    "Render → serviço agroclima-backend-python (ou -java-1) → aba <b>Logs</b>; as últimas linhas aparecem ao vivo; use o filtro por request_id;",
    "erros 500 nunca expõem stack trace ao cliente — o traceback fica no log do servidor (logger.exception) e o cliente vê apenas mensagem genérica + requestId;",
    "o log do Java está em INFO para br.com.agroclima e WARN para security/Hibernate (sem SQL com parâmetros);",
    "falhas de readiness e de auditoria (POST /api/audit-events) são registradas como warning sem derrubar a operação (best-effort por design);",
    "Netlify → Deploys → build log de cada commit (útil quando o build quebra após um push).",
]))

story.append(h2("4.3 Escalabilidade"))
story.append(P("<b>Comportamento sob aumento de usuários</b> e o que o provedor oferece em cada eixo:"))
story.append(data_table(
    ["Eixo", "O que acontece / o que o provedor oferece"],
    [
        ["Vertical", "troca de plano do web service no Render (Free → Starter US$ 7 → Standard US$ 25 → Pro): mais CPU/RAM sem mudar código; idem para o Railway MySQL (Hobby → Pro)"],
        ["Horizontal (APIs)", "numInstances > 1 nos planos pagos; as APIs são stateless (JWT, sem sessão em memória) — múltiplas instâncias atrás do balanceador do Render funcionam sem sticky sessions"],
        ["Horizontal (SPA)", "Netlify é CDN: o frontend escala globalmente por definição, com cache de borda, sem custo por requisição típica"],
        ["Vertical (banco)", "o Railway escala CPU/RAM/storage do MySQL com o plano; o pool HikariCP limita o paralelismo de conexões (connectionTimeZone=UTC, time_zone=UTC)"],
        ["Automático", "o Render não faz autoscaling em planos baixos; o autoscaling (por CPU) só entra em instâncias maiores/Enterprise; na prática, provisiona-se verticalmente e habilita-se horizontalmente"],
        ["Gargalo real", "MySQL (leituras agregadas de milhares de linhas por consulta — mitigado por índice em climate_reading(entry_id/channel) e retry/backoff) e o limite de requisições da ThingSpeak (canal gratuito) — não as APIs nem a CDN"],
    ],
    [3.0 * cm, 13.0 * cm],
))
story.append(P("Quadro 7 — Escalabilidade vertical, horizontal e automática", style_caption))

story.append(h2("4.4 Ponto de atenção: estado local do modelo de ML"))
story.append(P(
    "O único estado não compartilhado é MODEL_STORAGE_DIR (active.joblib + active.json), gravado no disco do contêiner. No plano free o disco é efêmero: cada redeploy descarta o modelo treinado (ele é re-treinável, mas as métricas do backtest se perdem). "
    "Com múltiplas instâncias, cada instância teria o seu modelo. Soluções em ordem de custo: (1) disco persistente pago no Render (bloco disk: comentado no render.yaml, 1 GB); (2) armazenamento de objetos (S3/R2) com os artefatos versionados; (3) re-treino sob demanda no boot, aceitável como mitigação documentada.",
))

story.append(h2("4.5 Limites atuais (síntese)"))
story.append(data_table(
    ["Limite", "Valor atual", "Impacto e mitigação"],
    [
        ["Free tier por serviço", "750 h/mês; 512 MB RAM; CPU compartilhada", "capacidade de ~1 instância pequena; upgrade vertical resolve"],
        ["Hibernação por inatividade", "spin-down após 15 min sem tráfego; cold start 30–60 s", "mitigar com workflow de uptime (30 min) durante a avaliação; ou Starter"],
        ["Horas gratuitas somadas (2 serviços)", "1.500 h/mês no total<br/>(750 + 750)", "suficiente para 1 serviço contínuo cada, 24/7"],
        ["Netlify bandwidth", "100 GB/mês", "à 10× o volume atual ainda cabe; Pro se estourar"],
        ["ThingSpeak (free)", "limite de mensagens/ano do canal", "a 10× continua viável; upgrade do canal se necessário"],
        ["GitHub Actions", "ilimitado em repos públicos (2000 min/mês se privado)", "folgado para este pipeline"],
        ["Railway Hobby", "US$ 5 de uso incluídos/mês", "MySQL pequeno cabe no incluído; exceder cobra uso"],
    ],
    [4.6 * cm, 4.6 * cm, 6.8 * cm],
))
story.append(P("Quadro 8 — Limites do plano atual e mitigações", style_caption))

# ================= 5. CUSTOS =================
story.append(h1("5 CUSTOS"))

story.append(h2("5.1 Método e premissas"))
story.extend(bullets([
    "Preços de tabela públicos (Render, Railway, Netlify, ThingSpeak, GitHub), em dólar americano; conversão aproximada R$ 5,20 por US$ 1,00, sem impostos de importação/tarifas de cartão;",
    "cenário “10×” = dez vezes o volume atual de usuários/requisições e banda, mesmo modelo de dados e mesma fonte climática (sem re-arquitetura);",
    "não inclui domínio próprio (~R$ 40/ano no Registro.br, se a equipe decidir registrar agroclima.app.br ou similar) nem ferramentas de observabilidade pagas;",
    "os valores podem mudar; as fontes são as calculadoras oficiais — ver 5.4 para as capturas pendentes de anexação.",
]))

story.append(h2("5.2 Cenário 1 — uso atual (avaliação, baixo tráfego)"))
story.append(data_table(
    ["Item", "Plano", "US$/mês"],
    [
        ["API Python (Render web service)", "Free (750 h, spin-down após 15 min ocioso)", "0,00"],
        ["API Java (Render web service)", "Free (750 h, spin-down após 15 min ocioso)", "0,00"],
        ["Frontend (Netlify)", "Free (100 GB banda; 300 min build)", "0,00"],
        ["MySQL (Railway)", "Hobby — US$ 5 de uso incluídos; consumo mínimo do MySQL", "5,00"],
        ["ThingSpeak (canal 3499301)", "Free (uso acadêmico)", "0,00"],
        ["GitHub + Actions", "Free (minutos ilimitados em repositórios públicos)", "0,00"],
        ["TOTAL — Cenário 1", "", "≈ US$ 5,00 (≈ R$ 26)"],
    ],
    [6.6 * cm, 6.6 * cm, 2.8 * cm],
))
story.append(P("Quadro 9 — Custo mensal no uso atual (free tiers + Railway Hobby)", style_caption))

story.append(h2("5.3 Cenário 2 — dez vezes mais usuários"))
story.append(data_table(
    ["Item", "Plano sugerido", "US$/mês"],
    [
        ["API Python (Render)", "Starter (0,5 CPU · 512 MB · sem spin-down)", "7,00"],
        ["API Java (Render)", "Starter (0,5 CPU · 512 MB · sem spin-down)", "7,00"],
        ["APIs (se CPU saturar)", "upgrade para Standard, 2 GB RAM — opção, +US$ 18 por serviço", "(+36,00)"],
        ["Frontend (Netlify)", "Free (banda ainda dentro de 100 GB) — Pro US$ 19 se estourar", "0,00–19,00"],
        ["MySQL (Railway)", "Hobby com excedente (CPU/RAM/egress ~US$ 5–10 acima do incluído); ou Pro", "≈ 10,00 (ou 20,00)"],
        ["Egress adicional", "Render/Railway além das franquias incluídas", "≈ 0–10,00"],
        ["ThingSpeak", "Free (limite anual de mensagens ainda atendido a 10×)", "0,00"],
        ["GitHub + Actions", "Free", "0,00"],
        ["TOTAL conservador", "Starter ×2 + Railway Hobby com excedente", "≈ US$ 24–43 (≈ R$ 125–224)"],
        ["TOTAL confortável", "Standard ×2 + Netlify Pro + Railway Pro", "≈ US$ 89 (≈ R$ 463)"],
    ],
    [6.6 * cm, 6.6 * cm, 2.8 * cm],
))
story.append(P("Quadro 10 — Custo mensal com dez vezes o volume atual (dois níveis de conforto)", style_caption))
story.append(P(
    "Leitura: o cenário 2 cabe entre ~US$ 24 e ~US$ 43 por mês no limite conservador (dois Starters + consumo excedente do Railway), e ~US$ 89 no patamar confortável (Standard com 2 GB ×2, Netlify Pro e Railway Pro). "
    "O gargalo econômico é o banco e o egress, não a CDN nem as APIs. Para a banca, o número de apresentador ideal é: <b>US$ 5 hoje; US$ 24–43 se a base de usuários decuplicar</b> — sem mudança de código, apenas de plano.",
))

story.append(h2("5.4 Fontes de preço e capturas da calculadora"))
story.append(P(
    "Fontes: Render (render.com/pricing — instance types e limites do free tier), Railway (railway.com/pricing — plano Hobby US$ 5 e cobrança por uso), Netlify (netlify.com/pricing — Free 100 GB/300 min, Pro US$ 19), ThingSpeak (mathworks.com/products/thingspeak — free para uso não comercial/acadêmico) e GitHub (github.com/features/actions — minutos grátis em repos públicos).",
))
story.append(note_box(
    "<b>Capturas pendentes:</b> o enunciado pede as capturas da calculadora do provedor. Este documento foi gerado a partir das tabelas públicas de preço em 30/11/2026; as imagens devem ser anexadas pela equipe (2 min): "
    "(1) Render — simulador com 2 web services Free (atual) e 2 Starter (10×); (2) Railway — plano Hobby e estimativa de uso; (3) Netlify — Free vs Pro. "
    "Salvar em docs/capturas/ e citar nesta seção, ou anexar ao AVA junto com este PDF. Passo a passo em docs/entrega/INSTRUCOES-ENTREGA.md (seção 7)."))

# ================= 6. DIFICULDADES E PRÓXIMOS PASSOS =================
story.append(h1("6 DIFICULDADES E PRÓXIMOS PASSOS"))
story.append(h2("6.1 O que deu errado e como foi resolvido"))
story.append(data_table(
    ["Dificuldade", "Tratamento"],
    [
        ["Free tier hiberna (spin-down após 15 min) e o cold start trava a demo ao vivo (30–60 s)",
         "Workflow agendado de uptime (30 min) mantém os serviços acordados durante a avaliação; alternativa: upgrade para Starter (sem hibernação)"],
        ["Render não oferece MySQL gerenciado; subir um MySQL “na mão” exigiria IaaS (VM) — contrário ao objetivo de PaaS",
         "Banco provisionado como serviço gerenciado no Railway (DBaaS), documentado neste relatório e cifrado em trânsito (TLS)"],
        ["Seed de demonstração do Java é LIGADO por padrão (26.280 leituras fictícias inseridas a cada primeiro boot em produção)",
         "Identificado na auditoria pré-entrega: SEED_CLIMATE_ENABLED=false no render.yaml do Java e no checklist; SQL de remoção documentado"],
        ["ddl-auto=update no application.yml (criaria/alteraria tabelas em produção)",
         "Produção roda com SPRING_JPA_HIBERNATE_DDL_AUTO=validate; Flyway é o único dono do schema"],
        ["Modelo de ML gravado em disco efêmero — cada redeploy descarta active.joblib",
         "Mitigação: re-treino sob demanda + documentação; correção planejada: disco persistente pago ou S3/R2"],
        ["Arquitetura local (proxy Vite same-origin) diverge da produção (SPA → APIs cross-origin com CORS)",
         "Duas configurações explícitas: VITE_API_* para produção e proxy só no dev; CORS explícito nas duas APIs; netlify.toml versiona a configuração do front"],
        ["Custos de egress não observáveis no free tier (não há dashboard de uso no Railway Hobby)",
         "Estimativa conservadora na Seção 5; monitorar a fatura se migrar para Pro"],
        ["Cold start do MySQL ao acordar o Railway (conexão ociosa derrubada)",
         "HikariCP com connection-timeout de 30 s e retry com backoff nas consultas HTTP Python→Java"],
    ],
    [8.2 * cm, 7.8 * cm],
))
story.append(P("Quadro 11 — Dificuldades encontradas e tratamento", style_caption))

story.append(h2("6.2 Próximos passos"))
story.extend(bullets([
    "Starter nos dois web services durante a janela de avaliação/apresentação (elimina o cold start por US$ 14/mês);",
    "disco persistente (Render, 1 GB) para o MODEL_STORAGE_DIR, ou migração dos artefatos para S3/R2 com URLs assinadas;",
    "PITR gerenciado para o MySQL (Railway/Aiven em plano superior) e restauração de teste trimestral documentada;",
    "staging: ambiente de demonstração separado (branch develop → serviço free homólogo) para não testar às cegas na produção;",
    "observabilidade: métricas e alertas de erro (Sentry free, Render Metrics), UptimeRobot para alerta externo ao GitHub;",
    "LGPD: endpoint de exclusão de conta, anonimização de e-mail sob demanda e política de privacidade linkada na SPA;",
    "migração opcional do MySQL para o PostgreSQL gerenciado do Render (single-vendor) — avaliar custo/benefício;",
    "storage de objetos (S3/R2) quando houver upload de arquivos (fotos de plantação, laudos);",
    "automação do dump de backup em GitHub Actions agendado (com o dump indo para bucket privado, nunca para o repositório).",
]))

# ================= 7. CONTRIBUIÇÃO DOS INTEGRANTES =================
story.append(h1("7 CONTRIBUIÇÃO DOS INTEGRANTES"))
story.append(P(
    "A contribuição de cada integrante pode ser auditada pelo histórico do GitHub (git shortlog -sne nos três repositórios) — o professor usa esse histórico para verificar a participação. "
    "Preencha e mantenha consistente com os commits reais:",
))
story.append(data_table(
    ["Integrante (nome completo)", "Papel no projeto", "Principais contribuições (módulos/commits)"],
    [
        ["[Integrante 1]", "Backend Java / Dados", "API de domínio Spring Boot: autenticação JWT, RBAC, Flyway/MySQL, integração ThingSpeak"],
        ["[Integrante 2]", "Backend analítico (Python)", "FastAPI: indicadores de exportação (GDD), alertas, previsão estatística e ML"],
        ["[Integrante 3]", "Frontend", "SPA: telas públicas e autenticadas, dashboards, integração com as APIs, Netlify"],
        ["[Integrante 4]", "DevOps / Nuvem", "Blueprint render.yaml, CI/CD GitHub Actions, Netlify, Railway, backups, este relatório"],
        ["[Integrante 5 — se houver]", "Banco de dados / QA", "modelagem MySQL, testes automatizados e de integração"],
    ],
    [4.0 * cm, 3.4 * cm, 8.6 * cm],
))
story.append(P("Quadro 12 — Contribuição dos integrantes (a preencher pela equipe, em consistência com os commits)", style_caption))
story.append(note_box(
    "<b>Observação:</b> as linhas acima são um modelo — a equipe deve substituir os colchetes pelos nomes reais e pelas contribuições efetivas de cada um, exatamente como constam no git log. "
    "O professor pode ajustar o conceito individualmente quando o histórico de commits e esta seção divergirem das respostas na apresentação."))

# ================= 8. REFERÊNCIAS =================
story.append(h1("8 REFERÊNCIAS"))
ref_style = S("Ref", firstLineIndent=0, leftIndent=18, spaceAfter=6, fontSize=10.5, leading=15)
references = [
    "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 14724: informação e documentação — trabalhos acadêmicos — apresentação</b>. Rio de Janeiro: ABNT, 2011.",
    "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 6023: informação e documentação — referências — elaboração</b>. Rio de Janeiro: ABNT, 2018.",
    "ASSOCIAÇÃO BRASILEIRA DE NORMAS TÉCNICAS. <b>NBR 10520: informação e documentação — citações em documentos — apresentação</b>. Rio de Janeiro: ABNT, 2023.",
    "KIM, P. et al. <b>The NIST definition of cloud computing</b> (NIST SP 800-145). Gaithersburg: NIST, 2011. Disponível em: https://csrc.nist.gov/publications/detail/sp/800-145/final. Acesso em: 30 nov. 2026.",
    "RENDER. <b>Blueprint specification</b>. Disponível em: https://render.com/docs/blueprint-spec. Acesso em: 30 nov. 2026.",
    "RENDER. <b>Deploy hooks</b>. Disponível em: https://render.com/docs/deploy-hooks. Acesso em: 30 nov. 2026.",
    "RENDER. <b>Web services — instance types and pricing</b>. Disponível em: https://render.com/pricing. Acesso em: 30 nov. 2026.",
    "RENDER. <b>Health checks</b>. Disponível em: https://render.com/docs/health-checks. Acesso em: 30 nov. 2026.",
    "RAILWAY. <b>MySQL on Railway / Pricing</b>. Disponível em: https://railway.com/pricing. Acesso em: 30 nov. 2026.",
    "NETLIFY. <b>Build and deploy — environment variables</b>. Disponível em: https://docs.netlify.com. Acesso em: 30 nov. 2026.",
    "NETLIFY. <b>Netlify pricing</b>. Disponível em: https://www.netlify.com/pricing/. Acesso em: 30 nov. 2026.",
    "GITHUB. <b>GitHub Actions — workflow_run event, scheduled events, encrypted secrets</b>. Disponível em: https://docs.github.com/actions. Acesso em: 30 nov. 2026.",
    "THINGSPEAK. <b>ThingSpeak documentation — channels and rate limits</b>. Disponível em: https://www.mathworks.com/help/thingspeak/. Acesso em: 30 nov. 2026.",
    "FLYWAY. <b>Flyway migrations documentation</b>. Disponível em: https://documentation.red-gate.com/fd. Acesso em: 30 nov. 2026.",
    "VMWARE (Spring). <b>Spring Boot Reference — relaxed binding, Actuator health probes</b>. Disponível em: https://docs.spring.io/spring-boot/. Acesso em: 30 nov. 2026.",
    "FASTAPI. <b>FastAPI documentation</b>. Disponível em: https://fastapi.tiangolo.com/. Acesso em: 30 nov. 2026.",
    "ENCODE. <b>Starlette &amp; Uvicorn documentation</b>. Disponível em: https://www.uvicorn.org/. Acesso em: 30 nov. 2026.",
]
for ref in references:
    story.append(P(ref, ref_style))

# ================= BUILD =================
doc = ReportDoc("relatorio-nuvem-agroclima.pdf")
doc.multiBuild(story)
print("PDF gerado: relatorio-nuvem-agroclima.pdf")
