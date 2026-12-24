"""Aferição do método com modas sintéticas.

Antes de acreditar na medida, ela é testada onde a resposta é conhecida: curvas
do modelo AED com ni/beta escolhido, ruído parecido com o real e velocidades
sorteadas. Elas passam pela mesma triagem e pela mesma medida das modas reais.
"""

import numpy as np
from scipy.signal import lfilter

import dados
import medidas
import modelo

# Ruído diário em escala logarítmica (ver medir_ruido). Usamos o quartil de
# cima do que foi medido nas modas reais, para aferir em condição difícil.
RUIDO = 0.25      # desvio padrão: erro relativo de uns 25% de um dia para outro
MEMORIA = 0.70    # correlação entre o ruído de um dia e o do dia seguinte
PISO = 0.03       # procura que sobra depois da moda, em fração do pico
VELOCIDADE = (2.0, 12.0)  # faixa de 1/beta, em dias


def medir_ruido(idioma="en"):
    """Quartis do desvio e da autocorrelação do ruído diário nas modas reais.

    O ruído é o que sobra em log(acessos) depois de retirar a forma geral da
    onda (polinômio de grau 4), entre as duas passagens por 25% do pico.
    """
    series = dados.ler_series(idioma)
    desvios, memorias = [], []
    for verbete, m in dados.selecionar(series, idioma).items():
        pico = m["indice_pico"]
        y = series[verbete][pico - m["subida25"]:pico + m["queda25"] + 1]
        ok = y > 0
        if ok.sum() < 25:
            continue
        x = np.linspace(0, 1, len(y))[ok]
        resto = np.log(y[ok]) - np.polyval(np.polyfit(x, np.log(y[ok]), 4), x)
        desvios.append(resto.std())
        memorias.append(np.corrcoef(resto[1:], resto[:-1])[0, 1])
    return np.quantile(desvios, [0.25, 0.5, 0.75]), np.quantile(memorias, [0.25, 0.5, 0.75])


def moda_sintetica(curva, sorteio):
    """Série diária de acessos de uma moda fictícia, com ruído e piso."""
    tempo, e, d = curva
    escala = np.exp(sorteio.uniform(*np.log(VELOCIDADE)))
    dias = np.arange(int(min(tempo[-1] * escala, 900)))
    y = np.interp(dias / escala, tempo, e / e.max() + PISO * d / d[-1])
    branco = sorteio.normal(size=len(y)) * RUIDO * np.sqrt(1 - MEMORIA ** 2)
    ruido = lfilter([1.0], [1.0, -MEMORIA], branco)
    v = np.full(len(y) + 700, np.nan)  # 300 dias antes da moda e 400 depois
    v[:300] = y[0]
    v[300:300 + len(y)] = y * np.exp(ruido)
    v[300 + len(y):] = y[-1]
    return 3e4 * v


def aferir(r0, p, modas=1500, semente=1):
    """Fração de quedas mais lentas e razão mediana em cada altura."""
    sorteio = np.random.default_rng(semente)
    tempo, _, e, d = modelo.rk4(1.0, 1.0 / r0, p, 1e-4, 60.0 + 12.0 * r0, 0.05)
    razoes = []
    while len(razoes) < modas:
        v = moda_sintetica((tempo, e, d), sorteio)
        m = dados.medir(v)
        if not dados.motivo_de_exclusao(m):
            razoes.append([q / s for s, q in (medidas.tempos(v, m, a) for a in medidas.ALTURAS)])
    razoes = np.array(razoes)
    return (razoes > 1).mean(axis=0), np.median(razoes, axis=0)


def tabela(r0s=(3, 5, 10), ps=(0, 0.1, 0.25, 0.5, 0.75, 1, 1.5, 2, 3)):
    linhas = []
    for r0 in r0s:
        for p in ps:
            fracao, mediana = aferir(r0, p)
            linhas.append({"r0": r0, "p": p,
                           **{f"mais_lentas_{a:.0%}": float(f) for a, f in zip(medidas.ALTURAS, fracao)},
                           **{f"razao_{a:.0%}": float(x) for a, x in zip(medidas.ALTURAS, mediana)}})
    return linhas


if __name__ == "__main__":
    desvio, memoria = medir_ruido()
    print("ruído diário nas modas reais (quartis): desvio", desvio.round(2), "memória", memoria.round(2))
    print("modas sintéticas: % com queda mais lenta e razão mediana, medidas a 75, 50 e 25% do pico")
    for r in tabela():
        print(f"R0 = {r['r0']:<3} ni/beta = {r['p']:<5}",
              " ".join(f"{r[f'mais_lentas_{a:.0%}']:5.0%}" for a in medidas.ALTURAS), "  ",
              " ".join(f"{r[f'razao_{a:.0%}']:5.2f}" for a in medidas.ALTURAS))
