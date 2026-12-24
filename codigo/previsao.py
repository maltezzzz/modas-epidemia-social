"""Quando a moda acaba? Teste da regra da razão.

No modelo AED a razão entre o tempo de queda e o tempo de subida não depende da
velocidade da moda, só de R0 e de ni/beta. Se as modas tiverem forma parecida,
basta cronometrar a subida para prever a queda:

    dias do pico até 25% dele = razão típica x dias de 25% até o pico

Cada moda é prevista com a razão mediana das outras (nunca com a própria).
"""

import numpy as np
from scipy.stats import wilcoxon

import ajuste
import dados
import medidas


def fator_de_erro(previsto, real):
    """1,0 = previsão perfeita; 2,0 = errou pelo dobro ou pela metade."""
    return np.exp(np.abs(np.log(np.asarray(previsto) / np.asarray(real))))


def pelo_ajuste(v, m, base):
    """Previsão do modelo ajustado só com o que se sabia quando a curva caiu a 80%."""
    s = dados.suavizar(v)
    pico = m["indice_pico"]
    hoje = pico + dados.dias_ate(s, pico, 0.8 * s[pico], +1) + 3  # a média de 7 dias fecha 3 dias depois
    inicio, y = ajuste.janela(v, m, hoje)
    a = ajuste.ajustar(y, base)
    futuro = ajuste.curva(a["parametros"], np.arange(3000.0), base)
    topo = int(np.argmax(futuro))
    abaixo = np.flatnonzero(futuro[topo:] <= 0.25 * s[pico])
    return inicio + topo + abaixo[0] - pico if len(abaixo) else np.nan


def comparar(idioma="en", com_ajuste=True):
    """Previsto/real de cada método, moda a moda, deixando uma de fora por vez."""
    series = dados.ler_series(idioma)
    modas = dados.selecionar(series, idioma)
    t = np.array([medidas.tempos(series[k], m) for k, m in modas.items()])
    subida, queda = t[:, 0], t[:, 1]
    outras = [np.arange(len(queda)) != i for i in range(len(queda))]
    previsoes = {
        "queda igual à subida": subida,
        "duração típica": np.array([np.median(queda[o]) for o in outras]),
        "regra da razão": np.array([np.median((queda / subida)[o]) * x for o, x in zip(outras, subida)]),
    }
    if com_ajuste:
        previsoes["modelo ajustado no início da queda"] = np.array(
            [pelo_ajuste(series[k], m, m["base"] * m["pico"]) for k, m in modas.items()])
    return list(modas), {nome: p / queda for nome, p in previsoes.items()}


def resumir(quocientes):
    """Fator de erro mediano e acerto dentro do dobro, com teste pareado contra a regra."""
    regra = fator_de_erro(quocientes["regra da razão"], 1.0)
    saida = {}
    for nome, quociente in quocientes.items():
        e = fator_de_erro(quociente, 1.0)
        ok = ~np.isnan(e)
        saida[nome] = {"fator_mediano": float(np.median(e[ok])),
                       "dentro_de_2x": float(np.mean(e <= 2)),  # sem previsão conta como erro
                       "p_contra_a_regra": None if nome == "regra da razão" else float(
                           wilcoxon(np.log(e[ok]), np.log(regra[ok])).pvalue)}
    return saida


def conhecido_no_pico():
    """Regra avaliada em todas as modas que pareciam modas no dia do pico.

    A seleção normal descarta as que não acabaram em um ano ou tiveram outra
    onda na queda, e isso só se sabe depois. Aqui elas entram na conta, e a que
    nunca voltou a 25% conta como erro.
    """
    series = dados.ler_series("en")
    modas = medidas.escolher(series, so_ate_o_pico=True)
    t = np.array([medidas.tempos(series[k], m) for k, m in modas.items()])
    r = t[:, 1] / t[:, 0]
    previsto = np.array([np.nanmedian(np.delete(r, i)) for i in range(len(r))])
    acertos = fator_de_erro(previsto, r) <= 2  # comparar razões é o mesmo que comparar dias
    return {"modas": len(r), "acertos": int(np.sum(acertos)), "acertos_espelho": int(np.sum(fator_de_erro(r, 1.0) <= 2))}


def em_outros_idiomas(razao):
    """Repete o teste fora do inglês e aplica lá a razão aprendida em inglês."""
    saida = {}
    for idioma in dados.IDIOMAS[1:]:
        if not (dados.DADOS / f"acessos_{idioma}.csv.gz").exists():
            continue
        tabela, resumo = medidas.analisar(idioma)
        subida = np.array([r["subida_25%"] for r in tabela])
        queda = np.array([r["queda_25%"] for r in tabela])
        regra, espelho = fator_de_erro(razao * subida, queda), fator_de_erro(subida, queda)
        saida[idioma] = {
            "modas": len(tabela),
            "lentas_50": resumo["50%"]["queda_mais_lenta"],
            "lentas_25": resumo["25%"]["queda_mais_lenta"],
            "mediana": resumo["25%"]["mediana"],
            "ic95": resumo["25%"]["ic95"],
            "acertos": int(np.sum(regra <= 2)),
            "acertos_espelho": int(np.sum(espelho <= 2)),
            "fator_mediano": float(np.median(regra)),
            "excecoes": [r["verbete"] for r in tabela if r["razao_25%"] <= 1],
        }
    return saida


if __name__ == "__main__":
    _, quocientes = comparar()
    print("previsão dos dias entre o pico e 25% dele (en, uma moda de fora por vez)")
    for nome, r in resumir(quocientes).items():
        p = "" if r["p_contra_a_regra"] is None else f"  p = {r['p_contra_a_regra']:.3f} contra a regra"
        print(f"{nome:36s} fator de erro mediano {r['fator_mediano']:.2f}"
              f"  dentro de 2x: {r['dentro_de_2x']:.0%}{p}")
    c = conhecido_no_pico()
    print(f"sem escolher pelo desfecho: {c['acertos']}/{c['modas']} dentro de 2x"
          f" (queda igual à subida: {c['acertos_espelho']}/{c['modas']})")
    razao = medidas.analisar("en")[1]["25%"]["mediana"]
    print(f"\nfora do inglês, com a razão aprendida em inglês ({razao:.2f})")
    for idioma, r in em_outros_idiomas(razao).items():
        print(f"{idioma}: {r['modas']} modas, queda mais lenta em {r['lentas_50']} (50%) e {r['lentas_25']} (25%),"
              f" razão mediana {r['mediana']:.2f}, dentro de 2x: {r['acertos']}"
              f" (queda igual à subida: {r['acertos_espelho']}); exceções: {', '.join(r['excecoes']) or 'nenhuma'}")
