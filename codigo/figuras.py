"""Figuras do artigo. Azul = entrar é mais contagioso; laranja = largar é mais contagioso."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

import afericao
import ajuste
import dados
import medidas
import modelo
import previsao

FIGURAS = dados.RAIZ / "figuras"
AZUL, LARANJA = "#257de0", "#f47230"
TINTA, CINZA, CINZA_CLARO, GRADE = "#191919", "#666666", "#b9b9b9", "#e6e6e6"
AZUIS = {0.75: "#84b9f3", 0.50: "#257de0", 0.25: "#0f4a96"}  # quanto mais baixa a altura, mais escuro
LARGURA = 6.7  # polegadas: largura do texto do artigo

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 7.5, "axes.labelsize": 7.5, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "axes.edgecolor": CINZA, "axes.linewidth": 0.6, "axes.labelcolor": TINTA, "text.color": TINTA,
    "xtick.color": CINZA, "ytick.color": CINZA, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
    "axes.spines.top": False, "axes.spines.right": False, "lines.solid_capstyle": "round",
    "mathtext.fontset": "cm", "savefig.dpi": 400, "figure.dpi": 110, "hatch.linewidth": 0.4,
    "hatch.color": CINZA,
})


def decimal(x, casas=1):
    return f"{x:.{casas}f}".replace(".", ",")


def letra(ax, texto, titulo="", x=0.0):
    ax.text(x, 1.07, texto, transform=ax.transAxes, fontsize=9.5, fontweight="bold", va="bottom")
    ax.text(x, 1.075, "     " + titulo, transform=ax.transAxes, fontsize=7.5, va="bottom")


def eixo_em_dias(eixo, valores):
    eixo.set_major_locator(FixedLocator(valores))
    eixo.set_minor_locator(NullLocator())
    eixo.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))


def salvar(fig, nome):
    FIGURAS.mkdir(exist_ok=True)
    fig.savefig(FIGURAS / f"{nome}.png")
    fig.savefig(FIGURAS / f"{nome}.svg")
    plt.close(fig)


# --------------------------------------------------------------------------

def figura_modelo(resumo):
    """Figura 1: o modelo, as três formas possíveis e o mapa da assimetria."""
    fig = plt.figure(figsize=(LARGURA, 3.6))
    grade = fig.add_gridspec(2, 2, height_ratios=[0.5, 1.7], hspace=0.40, wspace=0.28,
                             left=0.085, right=0.975, top=0.995, bottom=0.11)

    # a) diagrama
    ax = fig.add_subplot(grade[0, :])
    ax.set(xlim=(0, 10), ylim=(0, 1.2))
    ax.axis("off")
    ax.text(-0.62, 1.1, "a", fontsize=9.5, fontweight="bold", va="top")
    caixas = [(0.0, "Alheios", "ainda não entraram"), (3.6, "Empolgados", "estão na moda"),
              (8.15, "Desinteressados", "já largaram")]
    for x, nome, legenda in caixas:
        ax.add_patch(FancyBboxPatch((x, 0.16), 1.8, 0.80, boxstyle="round,pad=0,rounding_size=0.12",
                                    fc="#f4f4f4", ec="none", mutation_aspect=0.5))
        ax.text(x + 0.9, 0.68, nome, ha="center", va="center", fontsize=8.5, fontweight="bold")
        ax.text(x + 0.9, 0.36, legenda, ha="center", va="center", fontsize=7, color=CINZA)
    for x0, x1, cor, cima, baixo in [
            (1.88, 3.52, AZUL, r"contágio  $\beta\,a\,e$", "quem está na\nmoda atrai"),
            (5.48, 8.07, LARANJA, r"cansaço $\gamma\,e$  +  imitação $\nu\,e\,d$",
             "larga por conta própria\nou porque outros largaram")]:
        ax.add_patch(FancyArrowPatch((x0, 0.60), (x1, 0.60), arrowstyle="-|>", mutation_scale=11,
                                     lw=1.8, color=cor, shrinkA=0, shrinkB=0))
        ax.text((x0 + x1) / 2, 0.70, cima, ha="center", va="bottom", fontsize=8)
        ax.text((x0 + x1) / 2, 0.47, baixo, ha="center", va="top", fontsize=7, color=CINZA, linespacing=1.15)

    # b) três formas
    ax = fig.add_subplot(grade[1, 0])
    letra(ax, "b", "a forma da curva diz o que contagia mais", -0.13)
    for p, cor in [(1, CINZA), (0, AZUL), (3, LARANJA)]:
        t, _, e, _ = modelo.rk4(1.0, 0.2, p, 1e-5, 60, 0.02)
        subida, _ = modelo.tempos(5, p)
        x = (t - t[e.argmax()]) / subida[0]
        ax.plot(x, e / e.max(), color=cor, lw=2, zorder=3 if p != 1 else 2)
    ax.axhline(0.25, color=CINZA, lw=0.8, dashes=(5, 3), zorder=1)
    ax.text(-2.6, 0.268, "25% do pico", color=CINZA, fontsize=6.8, va="bottom")
    ax.axvline(0, color=GRADE, lw=0.8, zorder=0)
    for y, cor, texto in [(0.95, LARANJA, r"$\nu = 3\beta$: largar contagia mais," + "\na queda é mais rápida"),
                          (0.77, CINZA, r"$\nu = \beta$: empate," + "\nsubida e queda iguais"),
                          (0.59, AZUL, r"$\nu = 0$: ninguém imita," + "\na queda é mais lenta")]:
        ax.plot([1.42, 1.66], [y, y], color=cor, lw=2)
        ax.text(1.78, y, texto, fontsize=7, va="center", linespacing=1.15)
    ax.set(xlim=(-2.7, 4.1), ylim=(0, 1.04), xlabel="tempo desde o pico (1 = duração da subida)",
           ylabel="empolgados (fração do pico)")
    eixo_em_dias(ax.xaxis, [-2, -1, 0, 1, 2, 3, 4])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))

    # c) mapa
    ax = fig.add_subplot(grade[1, 1])
    letra(ax, "c", "duração da queda ÷ duração da subida", -0.13)
    r0s, ps = np.geomspace(1.5, 50, 60), np.linspace(0, 2, 61)
    z = np.log2([[modelo.razao(r, p) for r in r0s] for p in ps])
    cores = LinearSegmentedColormap.from_list("divergente", [LARANJA, "#f9c3a8", "#efefef", "#9dc8f7", "#2370cd"])
    mapa = ax.pcolormesh(r0s, ps, z, cmap=cores, vmin=-1.25, vmax=1.25, shading="gouraud", rasterized=True)
    q1, q3 = resumo["25%"]["quartis"]
    ax.contourf(r0s, ps, z, levels=np.log2([q1, q3]), colors="none", hatches=["/////"])
    ax.contour(r0s, ps, z, levels=np.log2([q1, q3]), colors=TINTA, linewidths=0.7, linestyles="solid")
    ax.contour(r0s, ps, z, levels=[np.log2(resumo["25%"]["mediana"])], colors=TINTA, linewidths=2)
    ax.axhline(1, color=TINTA, lw=1.2, dashes=(5, 3))
    ax.text(1.62, 1.05, r"$\nu = \beta$", fontsize=8, va="bottom")
    ax.text(8.7, 1.5, "largar é mais contagioso:\nqueda mais rápida", ha="center", va="center", fontsize=7)
    ax.text(8.7, 0.87, "entrar é mais contagioso: queda mais lenta", ha="center", va="center", fontsize=7)
    ax.annotate("modas reais\n(metade central)", (9.5, 0.27), (3.1, 0.56), fontsize=7, ha="center", va="center",
                linespacing=1.15, arrowprops=dict(arrowstyle="-", color=TINTA, lw=0.7, shrinkA=0, shrinkB=0))
    ax.set_xscale("log")
    eixo_em_dias(ax.xaxis, [2, 5, 10, 20, 50])
    ax.set(xlabel=r"$R_0 = \beta/\gamma$ (quantos cada empolgado atrai no começo)",
           ylabel=r"força da imitação, $\nu/\beta$", yticks=[0, 0.5, 1, 1.5, 2])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: decimal(v)))
    barra = fig.colorbar(mapa, ax=ax, pad=0.02, aspect=28, ticks=[-1, 0, 1])
    barra.ax.set_yticklabels(["½", "1", "2"])
    barra.outline.set_visible(False)
    barra.ax.tick_params(length=0)
    salvar(fig, "figura1")


def figura_modas(tabela, resumo):
    """Figura 2: um exemplo, todas as modas sobrepostas e subida contra queda."""
    series = dados.ler_series()
    modas = dados.selecionar(series)
    fig, eixos = plt.subplots(1, 3, figsize=(LARGURA, 2.55),
                              gridspec_kw=dict(left=0.066, right=0.992, top=0.885, bottom=0.165, wspace=0.36))

    # a) fidget spinner
    ax = eixos[0]
    letra(ax, "a", "fidget spinner, 2017", -0.19)
    v, m = series["Fidget spinner"], modas["Fidget spinner"]
    pico = m["indice_pico"]
    inicio, y = ajuste.janela(v, m)
    a = ajuste.ajustar(y, m["base"] * m["pico"])
    dias = np.arange(-42, 111)
    ax.plot(dias, v[pico + dias] / 1000, "o", ms=2.1, mew=0, color=CINZA_CLARO)
    t = np.arange(0, pico + 111 - inicio, 0.5)
    previsto = ajuste.curva(a["parametros"], t, m["base"] * m["pico"]) / 1000
    x = t + inicio - pico
    dentro = x <= m["queda25"]
    ax.plot(x[dentro], previsto[dentro], color=AZUL, lw=2)
    ax.plot(x[~dentro], previsto[~dentro], color=AZUL, lw=1.2, dashes=(3, 2))
    linha = next(r for r in tabela if r["verbete"] == "Fidget spinner")
    nivel = 0.25 * m["pico"] / 1000
    for x0, x1, texto in [(-linha["subida_25%"], 0, f"{linha['subida_25%']:.0f} dias"),
                          (0, linha["queda_25%"], f"{linha['queda_25%']:.0f} dias")]:
        ax.annotate("", (x0, nivel), (x1, nivel), arrowprops=dict(arrowstyle="<->", color=TINTA, lw=0.8,
                                                                  shrinkA=0, shrinkB=0, mutation_scale=6))
        ax.text((x0 + x1) / 2, nivel - 3, texto, ha="center", va="top", fontsize=6.5)
    ax.axvline(0, color=GRADE, lw=0.8, zorder=0)
    ax.text(38, 97, "modelo AED", fontsize=7, va="center")
    ax.plot([29, 36], [97, 97], color=AZUL, lw=2)
    ax.text(38, 87, "acessos por dia", fontsize=7, va="center")
    ax.plot([32.5], [87], "o", ms=3, mew=0, color=CINZA_CLARO)
    ax.set(xlim=(-44, 110), ylim=(0, 125), xlabel="dias desde o pico", ylabel="mil acessos por dia")

    # b) todas as modas na mesma escala
    ax = eixos[1]
    letra(ax, "b", f"{len(tabela)} modas na mesma escala", -0.19)
    grade_x = np.linspace(-2, 5, 281)
    curvas = []
    for r in tabela:
        s = dados.suavizar(series[r["verbete"]])
        p = modas[r["verbete"]]["indice_pico"]
        eixo = (np.arange(len(s)) - p) / r["subida_25%"]
        curvas.append(np.interp(grade_x, eixo, s / s[p], right=np.nan))
        ax.plot(grade_x, curvas[-1], color=CINZA_CLARO, lw=0.5, alpha=0.75)
    ax.plot(grade_x, np.nanmedian(curvas, axis=0), color=TINTA, lw=2)
    t, _, e, _ = modelo.rk4(1.0, 0.2, 0.0, 1e-6, 90, 0.02)
    ax.plot((t - t[e.argmax()]) / modelo.tempos(5, 0.0)[0][0], e / e.max(), color=AZUL, lw=2, dashes=(4, 1.6))
    ax.plot([1.35, 1.95], [0.93, 0.93], color=TINTA, lw=2)
    ax.text(2.1, 0.93, "mediana", fontsize=7, va="center")
    ax.plot([1.35, 1.95], [0.83, 0.83], color=AZUL, lw=2, dashes=(2.2, 1))
    ax.text(2.1, 0.83, r"modelo, $R_0=5$", fontsize=7, va="center")
    ax.set(xlim=(-2, 5), ylim=(0, 1.04), xlabel="tempo (1 = duração da subida)", ylabel="fração do pico")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))

    # c) subida contra queda
    ax = eixos[2]
    letra(ax, "c", "cada ponto é uma moda", -0.19)
    reta = np.array([5.5, 400])
    ax.plot(reta, reta, color=CINZA, lw=1, dashes=(5, 3), zorder=1)
    ax.plot(reta, reta * resumo["25%"]["mediana"], color=AZUL, lw=1.2, zorder=1)
    for r in tabela:
        lenta = r["razao_25%"] > 1
        ax.plot(r["subida_25%"], r["queda_25%"], "o", ms=5, color=AZUL if lenta else LARANJA,
                mec="white", mew=0.8, zorder=3)
    rotulos = {"Squid Game": ("Round 6", 5, -5, "left"), "Pokémon Go": ("Pokémon Go", 6, -4, "left"),
               "Labubu": ("Labubu", 5, -5, "left"), "Dubai chocolate": ("chocolate de Dubai", 4, 8, "right"),
               "PewDiePie vs T-Series": ("PewDiePie vs\nT-Series", 5, 0, "left")}
    for r in tabela:
        if r["verbete"] in rotulos:
            texto, dx, dy, lado = rotulos[r["verbete"]]
            ax.annotate(texto, (r["subida_25%"], r["queda_25%"]), (dx, dy), textcoords="offset points",
                        fontsize=6.6, ha=lado, va="center", linespacing=1.1, zorder=2,
                        bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.85))
    ax.annotate("fidget spinner", (float(linha["subida_25%"]), float(linha["queda_25%"])), (6.4, 150),
                fontsize=6.6, ha="left", va="center", zorder=2,
                arrowprops=dict(arrowstyle="-", color=CINZA, lw=0.6, shrinkA=1, shrinkB=3, relpos=(0.75, 0)))
    for y, cor, traco, texto in [(9.4, AZUL, (None, None), f"razão {decimal(resumo['25%']['mediana'])}"),
                                 (7.0, CINZA, (3, 2), r"razão 1 ($\nu=\beta$)")]:
        ax.plot([48, 68], [y, y], color=cor, lw=1.2, dashes=traco)
        ax.text(76, y, texto, fontsize=6.8, va="center")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set(xlim=(5.5, 400), ylim=(5.5, 400), xlabel="dias de subida (25% até o pico)",
           ylabel="dias de queda (pico até 25%)")
    eixo_em_dias(ax.xaxis, [7, 15, 30, 60, 120, 240])
    eixo_em_dias(ax.yaxis, [7, 15, 30, 60, 120, 240])
    salvar(fig, "figura2")
    return a


def figura_testes(resumo, sinteticas, quocientes):
    """Figura 3: aferição com modas sintéticas e qualidade das previsões."""
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(LARGURA, 2.5),
                                 gridspec_kw=dict(left=0.083, right=0.925, top=0.88, bottom=0.165, wspace=0.80))

    letra(ax, "a", "o método acerta quando a resposta é conhecida?", -0.15)
    linhas = [r for r in sinteticas if r["r0"] == 5]
    ax.axhline(0.5, color=GRADE, lw=0.8, zorder=0)
    ax.axvline(1, color=CINZA, lw=0.9, dashes=(5, 3), zorder=0)
    ax.text(1.05, 1.0, r"$\nu=\beta$", fontsize=8, va="center")
    desloca = {0.75: -0.06, 0.50: 0.0, 0.25: 0.06}
    for altura, cor in AZUIS.items():
        chave = f"{altura:.0%}"
        ax.plot([r["p"] for r in linhas], [r[f"mais_lentas_{chave}"] for r in linhas], color=cor, lw=2)
        r = resumo[chave]
        n, f = r["modas"], r["queda_mais_lenta"] / r["modas"]
        x = -0.28 + desloca[altura]
        ax.plot([x, x], wilson(f, n), color=cor, lw=1)
        ax.plot(x, f, "D", ms=4.5, color=cor, mec="white", mew=0.7, zorder=4)
        fim = linhas[-1][f"mais_lentas_{chave}"]
        ax.text(3.06, fim, f"a {chave}", fontsize=7, va="center")
    ax.text(-0.44, 0.215, "modas\nreais", fontsize=7, ha="left", va="center")
    ax.text(1.42, 0.80, "modas sintéticas\n" + r"com $R_0=5$ (linhas)", fontsize=7, ha="left", va="center")
    ax.set(xlim=(-0.5, 3.0), ylim=(0.15, 1.03), xlabel=r"força da imitação nas curvas sintéticas, $\nu/\beta$",
           ylabel="modas com queda mais lenta")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0%}"))
    eixo_em_dias(ax.xaxis, [0, 1, 2, 3])

    letra(bx, "b", "dias do pico até 25%: previsto ÷ real", -0.60)
    nomes = list(quocientes)
    ordem = sorted(nomes, key=lambda n: -np.nanmedian(previsao.fator_de_erro(quocientes[n], 1.0)))
    acertos = previsao.resumir(quocientes)
    bx.axvspan(0.5, 2, color="#f2f2f2", lw=0, zorder=0)
    bx.axvline(1, color=CINZA, lw=0.9, dashes=(5, 3), zorder=1)
    sorteio = np.random.default_rng(4)
    for i, nome in enumerate(ordem):
        cor = AZUL if nome == "regra da razão" else CINZA_CLARO
        q = quocientes[nome]
        bx.plot(q, i + sorteio.uniform(-0.17, 0.17, len(q)), "o", ms=4, color=cor, mec="white", mew=0.5, zorder=2)
        bx.plot([np.nanmedian(q)] * 2, [i - 0.3, i + 0.3], color=TINTA, lw=2, zorder=3)
        bx.text(1.03, i, f"{acertos[nome]['dentro_de_2x']:.0%}", va="center", ha="left", fontsize=7.5,
                transform=bx.get_yaxis_transform(), fontweight="bold" if cor == AZUL else "normal")
    bx.text(1.03, 1.0, "dentro\ndo dobro", fontsize=6.8, color=CINZA, ha="left", va="bottom",
            transform=bx.transAxes, linespacing=1.1)
    bx.set_xscale("log")
    bx.set(xlim=(0.11, 50), ylim=(-0.5, len(ordem) - 0.5), xlabel="previsto ÷ real (1 = acerto exato)")
    rotulo = {"modelo ajustado no início da queda": "modelo ajustado no\ninício da queda"}
    bx.set_yticks(range(len(ordem)), [rotulo.get(n, n) for n in ordem], color=TINTA, fontsize=7.5)
    bx.tick_params(axis="y", length=0)
    bx.spines["left"].set_visible(False)
    bx.xaxis.set_major_locator(FixedLocator([0.125, 0.25, 0.5, 1, 2, 4, 8, 16, 32]))
    bx.xaxis.set_minor_locator(NullLocator())
    bx.xaxis.set_major_formatter(FuncFormatter(
        lambda v, _: {0.125: "⅛", 0.25: "¼", 0.5: "½"}.get(v, f"{v:g}")))
    salvar(fig, "figura3")


def wilson(f, n, z=1.96):
    """Intervalo de 95% de Wilson para uma proporção."""
    centro = (f + z * z / (2 * n)) / (1 + z * z / n)
    meio = z * np.sqrt(f * (1 - f) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return centro - meio, centro + meio


if __name__ == "__main__":
    tabela, resumo = medidas.analisar()
    figura_modelo(resumo)
    figura_modas(tabela, resumo)
    figura_testes(resumo, afericao.tabela(r0s=(5,)), previsao.comparar()[1])
