"""Testes: cada peça é conferida contra uma resposta conhecida.

    python -m unittest discover testes -v
"""

import math
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "codigo"))
import ajuste
import dados
import medidas
import modelo


class Modelo(unittest.TestCase):
    CASOS = [(2, 0), (5, 0), (2, 0.75), (12, 0.83), (3, 3.3), (15, 3)]  # (R0, ni/beta)

    def test_populacao_nao_muda(self):
        for r0, p in self.CASOS:
            _, a, e, d = modelo.rk4(0.5, 0.5 / r0, 0.5 * p, 1e-5, 200)
            self.assertLess(np.abs(a + e + d - 1).max(), 1e-12)

    def test_runge_kutta_bate_com_scipy(self):
        for r0, p in self.CASOS:
            t, a, e, d = modelo.rk4(0.5, 0.5 / r0, 0.5 * p, 1e-5, 200)
            outra = modelo.resolve(0.5, 0.5 / r0, 0.5 * p, 1e-5, t)
            self.assertLess(np.abs(np.c_[a, e, d] - outra).max(), 1e-5)

    def test_solucao_exata_quando_ni_igual_a_beta(self):
        beta, gama, e0 = 0.5, 0.1, 1e-4
        t, a, e, _ = modelo.rk4(beta, gama, beta, e0, 120, 0.02)
        g, c = gama / beta, (1 - e0) * gama / beta  # a*(d + g) = c é constante
        raiz = math.sqrt((1 + g) ** 2 - 4 * c)
        r1, r2 = (1 + g + raiz) / 2, (1 + g - raiz) / 2
        x = (r1 - a[0]) / (a[0] - r2) * np.exp(beta * (r1 - r2) * t)
        exata = (r1 + r2 * x) / (1 + x)
        self.assertLess(np.abs(a - exata).max(), 1e-9)
        self.assertLess(np.abs(e - (1 + g - exata - c / exata)).max(), 1e-9)

    def test_pico_e_alcance(self):
        for r0, p in self.CASOS:
            _, a, e, _ = modelo.rk4(0.5, 0.5 / r0, 0.5 * p, 1e-7, 600)
            self.assertAlmostEqual(e.max(), modelo.altura_do_pico(r0, p), places=4)
            self.assertAlmostEqual(1 - a[-1], modelo.alcance(r0, p), places=4)

    def test_tamanho_final_classico_do_sir(self):
        for r0 in (1.2, 2, 5, 20):
            z = modelo.alcance(r0, 0)
            self.assertAlmostEqual(z, 1 - math.exp(-r0 * z), places=10)

    def test_imitacao_encolhe_a_moda(self):
        for r0 in (1.5, 3, 10):
            picos = [modelo.altura_do_pico(r0, p) for p in (0, 0.5, 1, 2, 5)]
            alcances = [modelo.alcance(r0, p) for p in (0, 0.5, 1, 2, 5)]
            self.assertEqual(picos, sorted(picos, reverse=True))
            self.assertEqual(alcances, sorted(alcances, reverse=True))


class Teorema(unittest.TestCase):
    """A queda é mais lenta que a subida, em qualquer altura, se e somente se ni < beta."""

    def test_sinal_em_qualquer_altura(self):
        sorteio = np.random.default_rng(0)
        for _ in range(300):
            r0 = math.exp(sorteio.uniform(math.log(1.3), math.log(30)))
            p = math.exp(sorteio.uniform(math.log(0.02), math.log(20)))
            altura = sorteio.uniform(0.05, 0.9)
            if abs(math.log(p)) < 0.15:
                continue  # perto do empate a diferença fica menor que o erro numérico
            for so_novos in (False, True):
                r = modelo.razao(r0, p, altura, so_novos)
                self.assertEqual(r > 1, p < 1, (r0, p, altura, so_novos, r))

    def test_empate(self):
        for r0 in (1.5, 3, 10):
            for so_novos in (False, True):
                self.assertAlmostEqual(modelo.razao(r0, 1.0, 0.25, so_novos), 1.0, places=3)

    def test_identidade_usada_na_prova(self):
        sorteio = np.random.default_rng(1)
        for _ in range(300):
            r0 = math.exp(sorteio.uniform(math.log(1.1), math.log(30)))
            p = math.exp(sorteio.uniform(math.log(0.05), math.log(20)))
            topo = modelo.exposicao_no_pico(r0, p)
            altura = sorteio.uniform(0.05, 0.95) * modelo.empolgados(topo, r0, p)
            f = lambda u: modelo.empolgados(u, r0, p) - altura
            u1, u2 = brentq(f, 0, topo), brentq(f, topo, modelo.exposicao_no_fim(r0, p) + 1e-9)
            inclinacao = lambda u: math.exp(-u) - math.exp(p * u) / r0
            x = (u2 - u1) / 2
            previsto = (math.exp(-u1) - math.exp(-u2)) * (1 / math.tanh(x) - p / math.tanh(p * x))
            self.assertAlmostEqual(inclinacao(u1) + inclinacao(u2), previsto, places=8)

    def test_vale_quando_so_se_sai_por_imitacao(self):
        # modelo de Cannarella e Spechler (gama = 0) com os valores ajustados ao MySpace
        t = np.linspace(0, 1500, 150001)
        e = modelo.resolve(0.0598, 0.0, 0.0268, 1e-4, t, d0=9.49e-4)[:, 1]
        pico, acima = e.argmax(), np.flatnonzero(e >= e.max() / 4)
        self.assertAlmostEqual((t[acima[-1]] - t[pico]) / (t[pico] - t[acima[0]]), 1.95, places=2)

    def test_modelo_de_boato_vira_um_sir(self):
        # quem larga ao encontrar empolgado ou desinteressado: SIR com outro R0
        for r0, p in ((3, 0.5), (5, 3), (10, 2)):
            u = np.linspace(0, 1, 200)
            boato = (1 + p) * -np.expm1(-u) - (1 / r0 + p) * u
            outro = (1 + p) / (1 / r0 + p)
            self.assertLess(np.abs(boato - (1 + p) * modelo.empolgados(u, outro, 0)).max(), 1e-12)
            self.assertGreater(modelo.razao(outro, 0), 1)

    def test_r0_equivalente_desfaz_a_razao(self):
        for r0 in (1.5, 3, 8, 25):
            self.assertAlmostEqual(modelo.r0_equivalente(modelo.razao(r0, 0)) / r0, 1, places=2)


class Medida(unittest.TestCase):
    @staticmethod
    def serie(subida, queda, topo=10000.0):
        """Triângulo: sobe em linha reta por `subida` dias e desce por `queda` dias."""
        v = np.full(1500, np.nan)
        v[200:1400] = 1.0
        v[600 - subida:601] = np.linspace(1, topo, subida + 1)
        v[600:601 + queda] = np.linspace(topo, 1, queda + 1)
        return v

    def test_triangulo(self):
        v = self.serie(80, 240)
        m = dados.medir(v)
        self.assertEqual(dados.motivo_de_exclusao(m), "")
        subida, queda = medidas.tempos(v, m)
        # a média de 7 dias empurra o pico até 3 dias para o lado mais lento, o que
        # encurta um pouco a queda medida: o erro joga contra a hipótese do artigo
        self.assertAlmostEqual(subida, 0.75 * 80, delta=3)
        self.assertAlmostEqual(queda, 0.75 * 240, delta=5)
        self.assertLess(queda / subida, 3)

    def test_criterios(self):
        self.assertEqual(dados.motivo_de_exclusao(dados.medir(self.serie(2, 100))), "salto de poucos dias")
        self.assertEqual(dados.motivo_de_exclusao(dados.medir(self.serie(60, 100, 500))), "pouca procura")
        duas = self.serie(60, 60)
        duas[625:640] = np.linspace(5800, 9500, 15)  # volta a subir antes de chegar a 25%
        self.assertEqual(dados.motivo_de_exclusao(dados.medir(duas)), "mais de uma onda")

    def test_caso_among_us(self):
        c = medidas.caso("caso_among_us_pt.csv")
        self.assertEqual(c["criterio_que_falha"], "")  # passaria na triagem do artigo
        self.assertGreater(c["razao"], 1)

    def test_google_trends(self):
        r = medidas.segunda_fonte()
        self.assertEqual(len(r), 12)
        validas = [x for x in r if x["situacao"] == "ok"]
        self.assertGreaterEqual(len(validas), 9)
        self.assertTrue(all(x["razao"] > 1 for x in validas))

    def test_ajuste_recupera_parametros(self):
        t = np.arange(120.0)
        y = ajuste.curva((0.2, 0.05, 1e-3, 5e4), t, 100.0)
        a = ajuste.ajustar(y, 100.0)
        self.assertAlmostEqual(a["r0"], 5.0, places=2)
        self.assertLess(a["erro"], 1e-4)


if __name__ == "__main__":
    unittest.main()
