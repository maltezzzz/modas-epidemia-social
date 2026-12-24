"""Ajuste do modelo AED sem imitação (ni = 0) à curva de uma moda.

    acessos(t) = base + K * e(t)

`base` é a procura anterior à moda, medida antes dela. São quatro parâmetros
livres: beta - gama (ritmo de subida), gama (cansaço), e0 (empolgados no
primeiro dia) e K (tamanho da onda). O erro é medido em escala logarítmica, ou
seja, em proporção: errar 10% no pico pesa o mesmo que errar 10% no começo.
"""

import math

import numpy as np
from scipy.optimize import least_squares

import dados
import modelo

MINIMO = np.array([0.005, 0.002, 1e-7, 0.3])  # K em múltiplos do maior dia
MAXIMO = np.array([4.0, 1.5, 0.2, 60.0])


def curva(parametros, t, base, residuo=0.0):
    """Acessos previstos. `residuo`: peso da procura de quem já largou a moda."""
    subida, gama, e0, k = parametros
    _, e, d = modelo.resolve(subida + gama, gama, 0.0, e0, t).T
    return base + k * (e + residuo * d)


def ajustar(y, base, piso="nenhum", partidas=10):
    """Mínimos quadrados em log a partir de vários pontos iniciais.

    piso: "nenhum", "constante" (procura fixa somada à onda) ou "residual"
    (procura proporcional a quem já largou). Serve para mostrar o quanto o R0
    ajustado depende dessa escolha.
    """
    t = np.arange(len(y), dtype=float)
    ok = y > 0
    alvo, maior = np.log(y[ok]), np.nanmax(y)
    baixo, alto = np.log(MINIMO), np.log(MAXIMO)
    if piso != "nenhum":  # quinto parâmetro
        baixo, alto = np.append(baixo, math.log(1e-5)), np.append(alto, math.log(0.5))

    def prever(q):
        p = np.exp(q)
        p[3] *= maior
        fixo = base + (p[4] * maior if piso == "constante" else 0.0)
        return curva(p[:4], t, fixo, p[4] if piso == "residual" else 0.0)

    sorteio = np.random.default_rng(0)
    melhor = None
    for _ in range(partidas):
        inicio = baixo + (alto - baixo) * sorteio.uniform(0.15, 0.85, len(baixo))
        r = least_squares(lambda q: np.log(np.maximum(prever(q)[ok], 1e-6)) - alvo,
                          inicio, bounds=(baixo, alto), max_nfev=200)
        if melhor is None or r.cost < melhor.cost:
            melhor = r
    p = np.exp(melhor.x)
    p[3] *= maior
    return {"parametros": p, "beta": p[0] + p[1], "gama": p[1], "r0": 1 + p[0] / p[1],
            "erro": math.sqrt(2 * melhor.cost / ok.sum())}


def janela(v, m, fim=None):
    """Trecho usado no ajuste: de 10% do pico, na subida, até 25%, na queda."""
    s = dados.suavizar(v)
    pico = m["indice_pico"]
    inicio = pico - m["subida25"]
    while inicio > 0 and s[inicio] > 0.10 * s[pico] and pico - inicio < 150:
        inicio -= 1
    return inicio, v[inicio:(fim or pico + m["queda25"]) + 1]


if __name__ == "__main__":
    series = dados.ler_series()
    modas = dados.selecionar(series)
    print("ajuste de cada moda até 25% do pico")
    for verbete, m in modas.items():
        _, y = janela(series[verbete], m)
        a = ajustar(y, m["base"] * m["pico"])
        print(f"{verbete[:34]:34s} beta {a['beta']:.3f}/dia  1/gama {1 / a['gama']:6.1f} dias"
              f"  R0 {a['r0']:7.2f}  erro típico {a['erro']:.0%}")
    print("\no R0 ajustado depende de como se trata a procura que sobra (Labubu, até 10% do pico)")
    v, m = series["Labubu"], modas["Labubu"]
    fim = m["indice_pico"] + dados.dias_ate(dados.suavizar(v), m["indice_pico"], 0.10 * m["pico"], 1)
    for piso in ("constante", "residual"):
        a = ajustar(janela(v, m, fim)[1], 0.0, piso)
        print(f"   piso {piso:10s} R0 {a['r0']:.1f}  erro típico {a['erro']:.0%}")
