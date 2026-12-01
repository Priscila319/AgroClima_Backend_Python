#!/usr/bin/env python3
"""Gera docs/diagrama-arquitetura-nuvem.png (e .svg).

Uso: python3 docs/render_diagrama.py
Requer: matplotlib (pip install matplotlib).
"""
from __future__ import annotations

from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import matplotlib.pyplot as plt

DARK = "#1e293b"
WHITE_BBOX = dict(boxstyle="round,pad=0.22", fc="white", ec="none", alpha=0.9)


def box(ax, x, y, w, h, text, *, fc, ec, fontsize=10, lw=1.8, weight="bold", text_color=DARK):
    ax.add_patch(
        FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.012,rounding_size=0.025",
            linewidth=lw, edgecolor=ec, facecolor=fc, zorder=3,
        )
    )
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, color=text_color, weight=weight, zorder=4, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, *, color=DARK, lw=1.8, mutation=16, style_line="solid", rad=0.0):
    ax.add_patch(
        FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=mutation,
                        linewidth=lw, color=color, linestyle=style_line,
                        connectionstyle=f"arc3,rad={rad}", zorder=2)
    )


def label(ax, x, y, text, *, color=DARK, fontsize=8, ha="center"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fontsize, color=color, zorder=5, bbox=WHITE_BBOX)


fig, ax = plt.subplots(figsize=(17.2, 9.6), dpi=200)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis("off")

ax.text(50, 97.6, "AgroClima Cloud — Arquitetura na Nuvem", ha="center", va="top",
        fontsize=19, weight="bold", color=DARK)
ax.text(50, 92.2, "Nuvem pública · implantação multicloud (Netlify + Render + Railway + ThingSpeak) · HTTPS em tudo",
        ha="center", va="top", fontsize=10.5, color="#475569")

# ---------- Faixa de CI/CD ----------
box(ax, 2.5, 74, 27, 12,
    "GitHub (SaaS)\nrepositórios do PI + histórico\nde commits e PRs",
    fc="#eef2ff", ec="#4f46e5", fontsize=9)
box(ax, 38, 74, 24, 12,
    "GitHub Actions (SaaS)\nCI: install · ruff · mypy · pytest\nbuild Docker · /health",
    fc="#eef2ff", ec="#4f46e5", fontsize=9)
box(ax, 71, 74, 26.5, 12,
    "CD automático no push na main\nRender (autoDeploy / deploy hook)\nNetlify (build on push)",
    fc="#eef2ff", ec="#4f46e5", fontsize=9)
arrow(ax, 29.7, 80, 37.8, 80, color="#4f46e5")
arrow(ax, 62.2, 80, 70.8, 80, color="#4f46e5")
label(ax, 66.5, 83.2, "CI verde", color="#4f46e5", fontsize=8)

# ---------- Navegador ----------
box(ax, 2.5, 46.5, 13.5, 11, "Navegador\ndo usuário\n(SPA)", fc="#f1f5f9", ec="#475569", fontsize=10.5)

# ---------- Netlify ----------
box(ax, 24, 46.5, 17, 11,
    "Netlify (PaaS)\nfrontend estático\nHTML/CSS/JS (+Vite)\nCDN global + TLS",
    fc="#e6fffb", ec="#0d9488", fontsize=8.5)
arrow(ax, 16.2, 52, 23.8, 52, color="#0f766e", lw=1.6)
label(ax, 20, 54.2, "HTTPS", color="#0f766e", fontsize=8)

# ---------- Render ----------
ax.add_patch(
    FancyBboxPatch((51, 17), 28.5, 47.5,
                   boxstyle="round,pad=0.014,rounding_size=0.03",
                   linewidth=2.2, edgecolor="#059669", facecolor="#f0fdf7", zorder=1)
)
ax.text(65.2, 61.9, "Render (PaaS) — web services Docker", ha="center", va="center",
        fontsize=10.5, weight="bold", color="#065f46", zorder=4)
box(ax, 53, 43.5, 24.5, 14,
    "API Python — FastAPI\nagroclima-backend-python.onrender.com\nanálises · GDD · alertas · ML",
    fc="#ffffff", ec="#059669", fontsize=8)
box(ax, 53, 21, 24.5, 14,
    "API Java — Spring Boot\nagroclima-backend-java-1.onrender.com\nJWT · RBAC · MySQL · ThingSpeak",
    fc="#ffffff", ec="#059669", fontsize=8)

# Navegador -> APIs do Render (direto; CORS). Arco por baixo da faixa de CI.
arrow(ax, 12.5, 46.4, 55.0, 45.2, color="#0f766e", lw=1.7, rad=0.28)
label(ax, 31, 33.2, "HTTPS a APIs do Render (CORS para\nhttps://agroclimacloud.netlify.app)", color="#0f766e", fontsize=8)

# ---------- Python -> Java ----------
arrow(ax, 65.2, 43.2, 65.2, 35.3, color="#065f46", lw=1.9)
label(ax, 65.2, 39.4, "HTTPS + X-Internal-Api-Key\n(+ Bearer JWT encaminhado)", color="#065f46", fontsize=7.5)

# ---------- Railway MySQL ----------
box(ax, 86.5, 22.5, 12, 17.5,
    "Railway\n(PaaS /\nDBaaS)\nMySQL 8\ngerenciado",
    fc="#f5f0ff", ec="#7c3aed", fontsize=9.5)
arrow(ax, 77.7, 27.5, 86.3, 30.5, color="#7c3aed", lw=1.8)
label(ax, 82.2, 24.6, "JDBC (TLS)", color="#7c3aed", fontsize=8)

# ---------- ThingSpeak ----------
box(ax, 86.5, 46.5, 12, 12.5,
    "ThingSpeak\n(SaaS)\ncanal 3499301\nfield1/field2",
    fc="#fff7ed", ec="#ea580c", fontsize=8.5)
arrow(ax, 77.7, 33.5, 86.3, 49.5, color="#ea580c", lw=1.8)
label(ax, 83.0, 41.6, "polling HTTPS\n(a cada 5 min)", color="#ea580c", fontsize=7.5)

# ---------- CD (deploy) ----------
arrow(ax, 76, 73.8, 70.5, 64.7, color="#4f46e5", lw=1.8, style_line=(0, (5, 4)))
label(ax, 77.5, 68.6, "autoDeploy\n(push na main)", color="#4f46e5", fontsize=7.5)
arrow(ax, 62, 73.8, 34.5, 57.7, color="#4f46e5", lw=1.8, style_line=(0, (5, 4)))
label(ax, 47.5, 66.4, "build on push\n(main)", color="#4f46e5", fontsize=7.5)

# ---------- Segredos / observabilidade (rodapé) ----------
box(ax, 2.5, 5, 45, 11.5,
    "Segredos e configuração\nGitHub Secrets (RENDER_DEPLOY_HOOK_URL) + variáveis do Render/Netlify/Railway\n.env.example no repositório (sem valores reais)",
    fc="#fefce8", ec="#ca8a04", fontsize=8.5)
box(ax, 52.5, 5, 45, 11.5,
    "Observabilidade\nlogs nos painéis do Render · X-Request-ID · /health e /ready (Python)\n/actuator/health (Java) · workflow 'Monitoramento (uptime)' no GitHub",
    fc="#fef2f2", ec="#dc2626", fontsize=8.5)

# ---------- Legenda ----------
legend_items = [
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#e6fffb", markeredgecolor="#0d9488", markersize=13, label="PaaS (Netlify)"),
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#f0fdf7", markeredgecolor="#059669", markersize=13, label="PaaS (Render)"),
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#f5f0ff", markeredgecolor="#7c3aed", markersize=13, label="PaaS/DBaaS (Railway MySQL)"),
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#fff7ed", markeredgecolor="#ea580c", markersize=13, label="SaaS (ThingSpeak)"),
    Line2D([0], [0], marker="s", color="w", markerfacecolor="#eef2ff", markeredgecolor="#4f46e5", markersize=13, label="SaaS (GitHub + Actions)"),
]
ax.legend(handles=legend_items, loc="lower center", ncols=5, frameon=False,
          fontsize=8.5, bbox_to_anchor=(0.5, -0.025))

fig.savefig("docs/diagrama-arquitetura-nuvem.png", bbox_inches="tight", facecolor="white")
fig.savefig("docs/diagrama-arquitetura-nuvem.svg", bbox_inches="tight", facecolor="white")
print("diagrama salvo")
