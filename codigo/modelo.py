"""Modelo compartimental AED para a ascensão e a queda de uma moda.

Três grupos, em frações da população (a + e + d = 1):

    A  alheios          ainda não entraram na moda
    E  empolgados       estão na moda e a espalham
    D  desinteressados  já largaram a moda

Equações:

    da/dt = -beta*a*e
    de/dt =  beta*a*e - gama*e - ni*e*d
    dd/dt =             gama*e + ni*e*d

    beta  contágio: ritmo em que um empolgado atrai alheios
    gama  cansaço: ritmo em que a pessoa larga a moda por conta própria
    ni    imitação: ritmo em que a pessoa larga porque outros já largaram

Com ni = 0 o sistema é o SIR de Kermack e McKendrick (1927).

A forma da curva depende só de R0 = beta/gama e da força relativa da imitação,
p = ni/beta. O valor de beta apenas estica ou encolhe o tempo.
"""

import math

import numpy as np
from scipy.integrate import odeint
from scipy.optimize import brentq


# --------------------------------------------------------------------------
# Solução numérica
# --------------------------------------------------------------------------

def derivadas(estado, t, beta, gama, ni):
    """Lado direito das EDOs."""
    a, e, d = estado
    contagio = beta * a * e
    abandono = gama * e + ni * e * d
    return (-contagio, contagio - abandono, abandono)


def rk4(beta, gama, ni, e0, dias, passo=0.1):
    """Integra o modelo com Runge-Kutta de quarta ordem (implementação própria).

    Devolve (t, a, e, d), com um ponto a cada `passo` dias.
    """
    n = int(round(dias / passo))
    t = np.linspace(0.0, n * passo, n + 1)
    saida = np.empty((n + 1, 3))
    y = saida[0] = (1.0 - e0, e0, 0.0)
    for i in range(n):
        k1 = derivadas(y, 0, beta, gama, ni)
        k2 = derivadas([v + passo / 2 * k for v, k in zip(y, k1)], 0, beta, gama, ni)
        k3 = derivadas([v + passo / 2 * k for v, k in zip(y, k2)], 0, beta, gama, ni)
        k4 = derivadas([v + passo * k for v, k in zip(y, k3)], 0, beta, gama, ni)
        y = [v + passo / 6 * (a + 2 * b + 2 * c + d) for v, a, b, c, d in zip(y, k1, k2, k3, k4)]
        saida[i + 1] = y
    return t, saida[:, 0], saida[:, 1], saida[:, 2]


def resolve(beta, gama, ni, e0, tempos, d0=0.0):
    """Mesma solução pelo LSODA do scipy, usada nos ajustes por ser mais rápida.

    Devolve uma matriz com as colunas a, e, d nos instantes `tempos`.
    """
    return odeint(derivadas, (1.0 - e0 - d0, e0, d0), tempos,
                  args=(beta, gama, ni), rtol=1e-9, atol=1e-12, mxstep=5000)


# --------------------------------------------------------------------------
# Solução analítica em função da exposição acumulada u = -ln(a)
#
# u cresce com o tempo (du/dt = beta*e) e conta quantos contatos com a moda um
# alheio já teve em média. Com quase todos alheios no começo e d(0) = 0:
#
#     d(u) = (exp(p*u) - 1) / (p*R0)        e(u) = 1 - exp(-u) - d(u)
# --------------------------------------------------------------------------

def desinteressados(u, r0, p):
    return np.expm1(p * u) / (p * r0) if p > 0 else u / r0


def empolgados(u, r0, p):
    return -np.expm1(-u) - desinteressados(u, r0, p)


def exposicao_no_pico(r0, p):
    """Instante (em u) do pico. Equivale a a_pico = R0^(-1/(1+p))."""
    return math.log(r0) / (1.0 + p)


def exposicao_no_fim(r0, p):
    """Segunda raiz de e(u) = 0: a moda acabou."""
    u_max = r0 if p == 0 else math.log1p(p * r0) / p  # aqui d(u) chega a 1
    if u_max > 34:  # exp(-34) ~ 1e-15: na prática ninguém ficou de fora
        return u_max
    return brentq(empolgados, exposicao_no_pico(r0, p), u_max, args=(r0, p), xtol=1e-14)


def altura_do_pico(r0, p):
    """Maior fração da população empolgada ao mesmo tempo."""
    return float(empolgados(exposicao_no_pico(r0, p), r0, p))


def alcance(r0, p):
    """Fração da população que entrou na moda em algum momento."""
    return -math.expm1(-exposicao_no_fim(r0, p))


def tempos(r0, p, alturas=(0.25,), so_novos=False, n=20001):
    """Duração da subida e da queda entre uma fração do pico e o pico.

    Resultado em unidades de 1/beta, um par de vetores com um valor por altura.
    `so_novos` troca a curva e (quem está na moda) por a*e (quem acabou de entrar).
    """
    fim = exposicao_no_fim(r0, p)
    z = np.linspace(0.0, 1.0, n)[1:-1]
    for _ in range(2):  # concentra pontos nas pontas, onde e(u) vai a zero
        z = 0.5 - 0.5 * np.cos(np.pi * z)
    u = fim * z
    e = empolgados(u, r0, p)
    u, e = u[e > 0], e[e > 0]
    t = np.concatenate([[0.0], np.cumsum(np.diff(u) * 0.5 * (1 / e[1:] + 1 / e[:-1]))])  # dt = du/e
    y = np.exp(-u) * e if so_novos else e
    k = int(np.argmax(y))
    niveis = np.asarray(alturas) * y[k]
    subida = t[k] - np.interp(niveis, y[:k + 1], t[:k + 1])
    queda = np.interp(-niveis, -y[k:], t[k:]) - t[k]
    return subida, queda


def razao(r0, p, altura=0.25, so_novos=False):
    """Tempo de queda dividido por tempo de subida. Vale 1 quando p = 1."""
    subida, queda = tempos(r0, p, (altura,), so_novos)
    return float(queda[0] / subida[0])


def r0_equivalente(razao_medida, altura=0.25):
    """R0 que produziria a razão medida se ninguém imitasse o abandono (p = 0)."""
    if razao_medida <= razao(1.01, 0.0, altura):
        return float("nan")
    return math.exp(brentq(lambda x: razao(math.exp(x), 0.0, altura) - razao_medida,
                           math.log(1.01), math.log(200.0), xtol=1e-4))


def imitacao_maxima(razao_medida, r0, altura=0.25):
    """Maior p compatível com a razão medida, para um dado R0 (0 se nem p = 0 alcança)."""
    if razao(r0, 0.0, altura) <= razao_medida:
        return 0.0
    return brentq(lambda p: razao(r0, p, altura) - razao_medida, 0.0, 1.0, xtol=1e-4)
