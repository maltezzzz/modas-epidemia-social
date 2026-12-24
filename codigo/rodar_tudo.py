"""Refaz todos os resultados do artigo a partir dos dados salvos (cerca de 1 minuto).

    python codigo/rodar_tudo.py

Grava tabelas e números em resultados/ e as figuras em figuras/. Não usa a
internet. Para refazer também a coleta, veja dados.py.
"""

import json
import math

import numpy as np

import afericao
import ajuste
import dados
import figuras
import medidas
import modelo
import previsao


def gravar_simulador(series, modas, tabela):
    """Curvas das modas reais usadas pela página simulador/index.html."""
    saida = []
    for r in sorted(tabela, key=lambda r: r["verbete"].lower()):
        s = dados.suavizar(series[r["verbete"]])
        pico, subida = modas[r["verbete"]]["indice_pico"], r["subida_25%"]
        dias = np.unique(np.linspace(-2.2 * subida, 5 * subida, 160).round().astype(int))
        dias = dias[(pico + dias >= 0) & (pico + dias < len(s) - 3)]
        r0 = r["r0_equivalente"]
        saida.append({"nome": r["verbete"], "subida": round(subida, 1),
                      "r0": None if np.isnan(r0) else round(min(r0, 25.0), 2),
                      "x": dias.tolist(), "y": (s[pico + dias] / s[pico]).round(3).tolist()})
    texto = json.dumps(saida, ensure_ascii=False, separators=(",", ":"))
    (dados.RAIZ / "simulador" / "modas.js").write_text(f"window.MODAS = {texto};\n", encoding="utf-8")


def main():
    n = {}
    print("1/5 medindo as modas")
    tabela, resumo = medidas.analisar("en")
    n["assimetria_en"] = resumo
    series = dados.ler_series("en")
    modas = medidas.escolher(series)
    n["sensibilidade"] = medidas.sensibilidade(series)
    n["por_janela"] = medidas.por_janela(series)
    n["por_altura"] = medidas.por_altura(series, modas)
    n["subconjuntos"] = medidas.subconjuntos(series, modas)
    n["caso_among_us"] = medidas.caso("caso_among_us_pt.csv")
    n["google_trends"] = medidas.segunda_fonte()
    n["correlacao_log_subida_queda"] = float(np.corrcoef(
        [math.log(r["subida_25%"]) for r in tabela], [math.log(r["queda_25%"]) for r in tabela])[0, 1])

    print("2/5 limites teóricos")
    mediana = resumo["25%"]["mediana"]
    n["r0_equivalente"] = {"mediana": modelo.r0_equivalente(mediana),
                           "quartis": [modelo.r0_equivalente(x) for x in resumo["25%"]["quartis"]],
                           "ic95": [modelo.r0_equivalente(x) for x in resumo["25%"]["ic95"]]}
    n["imitacao_maxima"] = {str(r0): modelo.imitacao_maxima(mediana, r0) for r0 in (5, 10, 20, 50)}
    n["imitacao_maxima_ic"] = {str(r0): modelo.imitacao_maxima(resumo["25%"]["ic95"][0], r0) for r0 in (5, 10, 20, 50)}
    n["imitacao_maxima_sem_piso"] = {
        str(r0): modelo.imitacao_maxima(resumo["25%_sem_piso"]["mediana"], r0) for r0 in (5, 10, 20, 50)}
    n["maior_razao_so_novos"] = max(modelo.razao(r0, 0.0, 0.25, so_novos=True)
                                    for r0 in np.geomspace(1.1, 50, 60))

    print("3/5 aferindo o método com modas sintéticas")
    desvio, memoria = afericao.medir_ruido()
    n["ruido"] = {"desvio": desvio.tolist(), "memoria": memoria.tolist()}
    n["afericao"] = afericao.tabela()
    # R0 que, passando pela medida com ruído, devolve a razão mediana observada
    r0s = np.array([3.0, 4.0, 5.0, 6.0, 7.0, 8.0])
    n["r0_descontado_o_ruido"] = float(np.interp(mediana, [afericao.aferir(r0, 0)[1][-1] for r0 in r0s], r0s))

    print("4/5 ajustando e prevendo")
    _, quocientes = previsao.comparar()
    n["previsao"] = previsao.resumir(quocientes)
    n["previsao_conhecido_no_pico"] = previsao.conhecido_no_pico()
    n["outros_idiomas"] = previsao.em_outros_idiomas(mediana)
    v, m = series["Labubu"], modas["Labubu"]
    fim = m["indice_pico"] + dados.dias_ate(dados.suavizar(v), m["indice_pico"], 0.10 * m["pico"], 1)
    trecho = ajuste.janela(v, m, fim)[1]
    n["labubu_piso"] = {piso: {k: a[k] for k in ("r0", "erro")} for piso, a in
                        ((p, ajuste.ajustar(trecho, 0.0, p)) for p in ("constante", "residual"))}

    print("5/5 desenhando as figuras")
    figuras.figura_modelo(resumo)
    spinner = figuras.figura_modas(tabela, resumo)
    n["fidget_spinner"] = {k: float(spinner[k]) for k in ("beta", "gama", "r0", "erro")}
    figuras.figura_testes(resumo, n["afericao"], quocientes)
    gravar_simulador(series, modas, tabela)

    with open(medidas.RESULTADOS / "numeros.json", "w", encoding="utf-8") as f:
        json.dump(n, f, ensure_ascii=False, indent=1)
    r = resumo["25%"]
    print(f"\npronto: em {r['queda_mais_lenta']} de {r['modas']} modas a queda foi mais lenta que a subida"
          f" (p = {r['p_sinal']:.1e}); razão mediana {r['mediana']:.2f}")


if __name__ == "__main__":
    main()
