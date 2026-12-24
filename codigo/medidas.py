"""Mede a assimetria das modas: quanto tempo para subir, quanto tempo para cair.

Pelo teorema do artigo, em qualquer altura da curva a queda dura mais que a
subida se, e somente se, ni < beta. Medir dois tempos basta para testar isso,
sem ajustar parâmetro nenhum.
"""

import csv
import datetime as dt

import numpy as np
from scipy.stats import binomtest, wilcoxon

import dados
import modelo

RESULTADOS = dados.RAIZ / "resultados"
ALTURAS = (0.75, 0.50, 0.25)


def cruzamento(s, pico, nivel, passo):
    """Dias (com fração, por interpolação) do pico até a curva cruzar `nivel`."""
    i = pico
    while s[i] > nivel:
        if not 0 <= i + passo < len(s):
            return np.nan
        i += passo
    return abs(i - pico) - (nivel - s[i]) / (s[i - passo] - s[i])


def tempos(v, m, altura=0.25, descontar_piso=False):
    """Tempo de subida e de queda entre `altura` (fração do pico) e o pico.

    Com `descontar_piso`, retira da subida a procura que já existia antes da
    moda e da queda a procura que sobrou depois dela (mediana entre 6 e 18
    meses após o pico). É a versão mais dura com a hipótese de queda lenta.
    """
    s = dados.suavizar(v)
    pico = m["indice_pico"]
    topo = s[pico]
    antes = depois = 0.0
    if descontar_piso:
        antes = m["base"] * topo
        resto = s[pico + 180:pico + 545]
        depois = np.median(resto) if len(resto) >= 30 else s[pico:-3].min()
    return (cruzamento(s, pico, antes + altura * (topo - antes), -1),
            cruzamento(s, pico, depois + altura * (topo - depois), +1))


def resumir(razoes):
    """Estatísticas de um conjunto de razões queda/subida."""
    r = np.asarray(razoes, dtype=float)
    r = r[~np.isnan(r)]
    sorteio = np.random.default_rng(0).choice(r, (20000, len(r)))
    lentas = int((r > 1).sum())
    return {
        "modas": len(r),
        "queda_mais_lenta": lentas,
        "p_sinal": binomtest(lentas, len(r), 0.5).pvalue,
        "p_wilcoxon": wilcoxon(np.log(r)).pvalue,
        "mediana": float(np.median(r)),
        "ic95": [float(x) for x in np.quantile(np.median(sorteio, axis=1), [0.025, 0.975])],
        "quartis": [float(x) for x in np.quantile(r, [0.25, 0.75])],
    }


def analisar(idioma="en"):
    """Mede todas as modas do idioma, grava a tabela e devolve (tabela, resumo)."""
    series = dados.ler_series(idioma)
    modas = dados.selecionar(series, idioma)
    tabela = []
    for verbete, m in modas.items():
        linha = {"verbete": verbete, "data_pico": m["data_pico"].isoformat(),
                 "acessos_no_pico": round(m["pico"])}
        for altura in ALTURAS:
            subida, queda = tempos(series[verbete], m, altura)
            linha[f"subida_{altura:.0%}"] = subida
            linha[f"queda_{altura:.0%}"] = queda
            linha[f"razao_{altura:.0%}"] = queda / subida
        subida, queda = tempos(series[verbete], m, 0.25, descontar_piso=True)
        linha["razao_25%_sem_piso"] = queda / subida
        linha["r0_equivalente"] = modelo.r0_equivalente(linha["razao_25%"])
        tabela.append(linha)
    tabela.sort(key=lambda r: -r["acessos_no_pico"])
    RESULTADOS.mkdir(exist_ok=True)
    with open(RESULTADOS / f"medidas_{idioma}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(tabela[0]))
        w.writeheader()
        w.writerows({k: f"{x:.2f}" if isinstance(x, float) else x for k, x in r.items()} for r in tabela)
    resumo = {f"{a:.0%}": resumir([r[f"razao_{a:.0%}"] for r in tabela]) for a in ALTURAS}
    resumo["25%_sem_piso"] = resumir([r["razao_25%_sem_piso"] for r in tabela])
    return tabela, resumo


def razoes(series, modas, altura=0.25):
    """Razão queda/subida de cada moda, como vetor."""
    t = np.array([tempos(series[k], m, altura) for k, m in modas.items()])
    return t[:, 1] / t[:, 0]


def contar(r):
    return {"modas": len(r), "mais_lentas": int(np.sum(r > 1)), "mediana": float(np.median(r))}


def escolher(series, idioma="en", **opcoes):
    """Modas que passam nos critérios em vigor, sem gravar a triagem."""
    todas = ((k, dados.medir(v)) for k, v in series.items())
    return {k: m for k, m in todas if not dados.motivo_de_exclusao(m, idioma, **opcoes)}


def sensibilidade(series):
    """Repete o teste em inglês mudando um critério de seleção por vez."""
    variacoes = {
        "PICO_MINIMO": [{"en": 500}, {"en": 2000}, {"en": 5000}],
        "SUBIDA_MINIMA": [7, 10, 14, 21],
        "QUEDA_MAXIMA": [90, 180, 730],
        "BASE_MAXIMA": [0.05, 0.15, 0.20],
        "RECAIDA_MAXIMA": [0.15, 0.35, 0.50],
    }
    saida = []
    for nome, valores in variacoes.items():
        original = getattr(dados, nome)
        for valor in valores:
            setattr(dados, nome, valor)
            saida.append({"criterio": nome, "valor": valor["en"] if isinstance(valor, dict) else valor,
                          **contar(razoes(series, escolher(series)))})
        setattr(dados, nome, original)
    return saida


def por_janela(series, janelas=(3, 5, 7, 9, 11, 15)):
    """Repete o teste com outras médias móveis, exigindo subida maior que a janela."""
    original = dados.JANELA, dados.SUBIDA_MINIMA
    saida = []
    for janela in janelas:
        dados.JANELA, dados.SUBIDA_MINIMA = janela, janela + 1
        saida.append({"janela": janela, **contar(razoes(series, escolher(series)))})
    dados.JANELA, dados.SUBIDA_MINIMA = original
    return saida


def por_altura(series, modas, alturas=(0.10, 0.15, 0.20, 0.25, 0.30, 0.40, 0.50, 0.75)):
    return [{"altura": a, **contar(razoes(series, modas, a))} for a in alturas]


def subconjuntos(series, modas):
    """O resultado se mantém sem lançamentos, sem ondas repetidas e só com verbetes antigos?"""
    notas = dados.observacoes()
    r = dict(zip(modas, razoes(series, modas)))

    def ja_existia(k):  # 60 dias com leitores antes de a onda passar de 25%
        m = modas[k]
        return np.sum(series[k][:m["indice_pico"] - m["subida25"]] >= 10) >= 60

    return {"sem_lancamentos": resumir([x for k, x in r.items() if notas.get(k) != "lançamento"]),
            "sem_ondas_repetidas": resumir([x for k, x in r.items() if notas.get(k) != "mesma onda"]),
            "verbetes_antigos": resumir([x for k, x in r.items() if ja_existia(k)])}


def segunda_fonte():
    """Repete a medida nas buscas do Google (índice de 0 a 100 do Google Trends).

    Aplica os critérios de subida, queda e onda única. Os de pico mínimo e de
    procura anterior ficam de fora, porque o índice é relativo e a janela lida
    começa perto da onda. O dado semanal vale para os sete dias da semana, e só
    entram dias com a média móvel completa.
    """
    grupos = {}
    with open(dados.DADOS / "google_trends.csv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            g = grupos.setdefault(r["moda"], {"regiao": r["regiao"], "inicio": r["data"], "diario": []})
            g["diario"] += [float(r["indice"])] * int(r["dias"])
    saida = []
    for moda, g in grupos.items():
        s = np.convolve(g["diario"], np.ones(dados.JANELA) / dados.JANELA, mode="valid")
        pico = int(np.argmax(s))
        nivel = 0.25 * s[pico]
        subida, queda = cruzamento(s, pico, nivel, -1), cruzamento(s, pico, nivel, +1)
        inicio = dt.date.fromisoformat(g["inicio"]) + dt.timedelta(dados.JANELA // 2)
        linha = {"moda": moda, "regiao": g["regiao"], "data_pico": (inicio + dt.timedelta(pico)).isoformat(),
                 "subida": float(subida), "queda": float(queda), "razao": float(queda / subida), "situacao": "ok"}
        if np.isnan(subida) or np.isnan(queda):
            linha["situacao"] = "não voltou a 25%"
        elif np.ceil(queda) > dados.QUEDA_MAXIMA:
            linha["situacao"] = "não acabou em um ano"
        elif np.ceil(subida) < dados.SUBIDA_MINIMA:
            linha["situacao"] = "salto de poucos dias"
        else:
            sobe, desce = s[pico - int(subida):pico + 1], s[pico:pico + int(queda) + 1]
            repique = max(np.max(np.maximum.accumulate(sobe) - sobe), np.max(desce - np.minimum.accumulate(desce)))
            if repique > dados.RECAIDA_MAXIMA * s[pico]:
                linha["situacao"] = "mais de uma onda"
        saida.append(linha)
    return saida


def caso(arquivo, idioma="pt"):
    """Mede uma moda de fora da amostra, guardada em arquivo próprio em dados/."""
    with open(dados.DADOS / arquivo, encoding="utf-8", newline="") as f:
        serie = [(dt.date.fromisoformat(r["data"]), float(r["acessos"])) for r in csv.DictReader(f)]
    v = dados._vetor(serie)
    m = dados.medir(v)
    subida, queda = tempos(v, m)
    return {"data_pico": m["data_pico"].isoformat(), "acessos_no_pico": float(m["pico"]),
            "subida": float(subida), "queda": float(queda), "razao": float(queda / subida),
            "criterio_que_falha": dados.motivo_de_exclusao(m, idioma)}


if __name__ == "__main__":
    for idioma in dados.IDIOMAS:
        if (dados.DADOS / f"acessos_{idioma}.csv.gz").exists():
            tabela, resumo = analisar(idioma)
            print(f"\n== {idioma}: {len(tabela)} modas")
            for altura, r in resumo.items():
                print(f"{altura:>13}: queda mais lenta em {r['queda_mais_lenta']}/{r['modas']}"
                      f" (p = {r['p_sinal']:.1e}), razão mediana {r['mediana']:.2f}"
                      f" [{r['ic95'][0]:.2f}; {r['ic95'][1]:.2f}]")
    series = dados.ler_series()
    modas = escolher(series)
    print("\n== robustez em inglês, a 25% do pico")
    for r in sensibilidade(series):
        print(f"{r['criterio']:>15} = {r['valor']:<5} {r['mais_lentas']}/{r['modas']}, razão {r['mediana']:.2f}")
    for r in por_janela(series):
        print(f"{'média móvel':>15} = {r['janela']:<5} {r['mais_lentas']}/{r['modas']}, razão {r['mediana']:.2f}")
    for r in por_altura(series, modas):
        print(f"{'altura':>15} = {r['altura']:<5.0%} {r['mais_lentas']}/{r['modas']}, razão {r['mediana']:.2f}")
    for nome, r in subconjuntos(series, modas).items():
        print(f"{nome:>21} {r['queda_mais_lenta']}/{r['modas']}, razão {r['mediana']:.2f}, p = {r['p_sinal']:.1e}")
