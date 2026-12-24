"""Consulta qualquer moda que tenha verbete na Wikipédia.

    python codigo/moda.py "Labubu"
    python codigo/moda.py "Labubu" --idioma pt
    python codigo/moda.py "Labubu" --ate 2025-08-10     (como se hoje fosse 10/08/2025)

Baixa os acessos diários, diz em que fase a moda está, compara subida e queda e
prevê quando o interesse volta a 25% do pico. A previsão foi aprendida na
Wikipédia em inglês e erra mais nos outros idiomas.
"""

import argparse
import datetime as dt
import json

import numpy as np

import dados
import medidas
import modelo


def carregar(verbete, idioma, ate):
    """Série diária do verbete, somados os títulos antigos, até a data pedida."""
    serie = dados.baixar_acessos(verbete, idioma, fim=ate)
    if not serie:
        raise SystemExit(f'Sem acessos para "{verbete}" na Wikipédia "{idioma}". Confira o título exato.')
    v = dados._vetor(serie)
    for velho in dados.titulos_antigos(verbete, dados.medir(v)["data_pico"], idioma):
        outro = dados._vetor(dados.baixar_acessos(velho, idioma, fim=ate))
        v = np.where(np.isnan(v) & np.isnan(outro), np.nan, np.nansum([v, outro], axis=0))
    return v[:(serie[-1][0] - dados.PRIMEIRO_DIA).days + 1]


def descrever(v, razao, quartis):
    m = dados.medir(v)
    s = dados.suavizar(v)
    ultimo = len(s) - 4  # último dia com média de 7 dias completa
    agora = s[ultimo] / m["pico"]
    dia = lambda n: (m["data_pico"] + dt.timedelta(days=round(n))).strftime("%d/%m/%Y")
    acessos = f"{m['pico']:,.0f}".replace(",", ".")
    print(f"pico: {dia(0)}, com {acessos} acessos por dia")
    print(f"agora: {agora:.0%} do pico")
    if m["subida25"] is None or m["subida25"] < dados.SUBIDA_MINIMA:
        print("a subida levou menos de uma semana: foi um salto, não dá para cronometrar")
        return
    if m["indice_pico"] >= ultimo - 3 or agora > 0.8:
        print("ainda não caiu 20% desde o maior valor: o pico pode não ter chegado, sem previsão")
        return
    subida = medidas.cruzamento(s, m["indice_pico"], 0.25 * m["pico"], -1)
    queda = medidas.cruzamento(s[:ultimo + 1], m["indice_pico"], 0.25 * m["pico"], +1)
    print(f"subida de 25% até o pico: {subida:.0f} dias")
    if np.isnan(queda):
        print(f"previsão: volta a 25% do pico perto de {dia(razao * subida)}"
              f" (metade das modas cai entre {dia(quartis[0] * subida)} e {dia(quartis[1] * subida)})")
        return
    r = queda / subida
    print(f"queda até 25%: {queda:.0f} dias", f"({r:.1f} vezes a subida)".replace(".", ","))
    if r > 1:
        print("no modelo, queda mais lenta é sinal de que entrar contagia mais do que largar")
        print(f"R0 equivalente, se ninguém largou por imitação: {modelo.r0_equivalente(r):.1f}".replace(".", ","))
    else:
        print("no modelo, queda mais rápida é sinal de que largar contagia mais, ou de que um evento encerrou a moda")
    print("(uma moda sozinha não prova nada: o ruído inverte o sinal em parte dos casos, veja o artigo)")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Fase e previsão de uma moda a partir dos acessos na Wikipédia.")
    p.add_argument("verbete", help='título exato do verbete, por exemplo "Fidget spinner"')
    p.add_argument("--idioma", default="en", help="en, pt, es... (padrão: en)")
    p.add_argument("--ate", type=dt.date.fromisoformat, default=dados.ULTIMO_DIA,
                   help="ignora o que veio depois desta data (AAAA-MM-DD)")
    a = p.parse_args()
    with open(medidas.RESULTADOS / "numeros.json", encoding="utf-8") as f:
        aprendido = json.load(f)["assimetria_en"]["25%"]
    print(f"{a.verbete} (Wikipédia {a.idioma}, até {min(a.ate, dados.ULTIMO_DIA):%d/%m/%Y})")
    descrever(carregar(a.verbete, a.idioma, min(a.ate, dados.ULTIMO_DIA)),
              aprendido["mediana"], aprendido["quartis"])
