"""Coleta e seleção das modas.

Fonte: acessos diários aos verbetes da Wikipédia (Wikimedia Pageviews API,
dados abertos em CC0). O quadro de partida são as categorias "2010s fads and
trends" e "2020s fads and trends" da Wikipédia em inglês, menos os verbetes
ligados a saúde, substâncias ou risco físico, que ficam fora por escopo (lista
em dados/fora_do_escopo.csv). Os mesmos verbetes são buscados na Wikipédia em
português, espanhol, alemão e francês, para repetir a análise com outros
públicos. A seleção usa critérios numéricos iguais para todos.

    python codigo/dados.py selecionar   refaz a triagem a partir dos dados salvos
    python codigo/dados.py baixar pt    refaz a coleta de um idioma (lenta: a API limita o ritmo)
"""

import csv
import datetime as dt
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
DADOS = RAIZ / "dados"

PRIMEIRO_DIA = dt.date(2015, 7, 1)  # início da série pública de acessos
ULTIMO_DIA = dt.date(2026, 12, 18)
CATEGORIAS = ["Category:2010s fads and trends", "Category:2020s fads and trends"]
IDIOMAS = ("en", "pt", "es", "de", "fr")
CABECALHO = {"User-Agent": "modas-epidemia-social/1.0 (trabalho universitario; python-urllib)"}

JANELA = 7  # dias da média móvel que tira o sobe e desce da semana

# Critérios de seleção ------------------------------------------------------
PICO_MINIMO = {"en": 1000, "pt": 100, "es": 100, "de": 100, "fr": 100}  # acessos por dia, média de 7 dias
SUBIDA_MINIMA = 8         # a subida de 25% até o pico tem de passar da janela: um salto de um
                          # dia, visto pela média de 7 dias, parece uma subida de 6 a 7 dias
QUEDA_MAXIMA = 365        # dias do pico até voltar a 25% dele: moda que não acaba não entra
BASE_MAXIMA = 0.10        # procura anterior à moda, em fração do pico
RECAIDA_MAXIMA = 0.25     # maior repique dentro da onda, em fração do pico


# --------------------------------------------------------------------------
# Coleta
# --------------------------------------------------------------------------

def _json(url, tentativas=10):
    """Lê um JSON respeitando o limite de ritmo do servidor."""
    erro = ""
    for k in range(tentativas):
        try:
            pedido = urllib.request.Request(url, headers=CABECALHO)
            with urllib.request.urlopen(pedido, timeout=60) as resposta:
                return json.load(resposta)
        except urllib.error.HTTPError as e:
            if e.code == 404:  # sem acessos registrados no período
                return None
            erro = f"HTTP {e.code}"
            time.sleep(float(e.headers.get("retry-after") or 5 * (k + 1)))
        except (urllib.error.URLError, TimeoutError) as e:
            erro = str(e)
            time.sleep(5 * (k + 1))
    raise RuntimeError(f"{url}: {erro}")


def _api(idioma, **consulta):
    """Consulta à API da Wikipédia, juntando as páginas de resultado."""
    continua = {}
    while True:
        j = _json(f"https://{idioma}.wikipedia.org/w/api.php?"
                  + urllib.parse.urlencode({"action": "query", "format": "json", **consulta, **continua}))
        yield j["query"]
        if "continue" not in j:
            return
        continua = j["continue"]


def fora_do_escopo():
    with open(DADOS / "fora_do_escopo.csv", encoding="utf-8", newline="") as f:
        return {r["verbete"] for r in csv.DictReader(f)}


def listar_verbetes(idioma="en"):
    """Verbetes do quadro de partida, no idioma pedido."""
    ingles = {m["title"] for c in CATEGORIAS
              for q in _api("en", list="categorymembers", cmtitle=c, cmlimit=500, cmtype="page")
              for m in q["categorymembers"] if m["ns"] == 0}
    ingles = sorted(ingles - fora_do_escopo())
    if idioma == "en":
        return ingles
    outros = set()
    for i in range(0, len(ingles), 50):
        for q in _api("en", prop="langlinks", lllang=idioma, lllimit=500,
                      titles="|".join(ingles[i:i + 50])):
            for pagina in q["pages"].values():
                outros.update(link["*"] for link in pagina.get("langlinks", []))
    return sorted(outros)


def baixar_acessos(titulo, idioma="en", inicio=PRIMEIRO_DIA, fim=ULTIMO_DIA):
    """Acessos diários de leitores humanos, como lista de (data, acessos)."""
    artigo = urllib.parse.quote(titulo.replace(" ", "_"), safe="")
    j = _json("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
              f"{idioma}.wikipedia/all-access/user/{artigo}/daily/{inicio:%Y%m%d}/{fim:%Y%m%d}")
    itens = j["items"] if j else []
    return [(dt.datetime.strptime(i["timestamp"][:8], "%Y%m%d").date(), i["views"]) for i in itens]


# "moved page [[A]] to [[B]]" em inglês, português, espanhol, alemão e francês
MUDANCA = re.compile(r"(?:mov|traslad|verschob|déplac)\w*[^\[]*\[\[:?(.+?)\]\] (?:to|para|a|nach|vers) \[\[:?(.+?)\]\]")


def titulos_antigos(verbete, pico, idioma="en"):
    """Títulos que o verbete teve perto da onda e que hoje redirecionam para ele.

    A API conta os acessos por título. Se a página muda de nome no meio da
    moda, a série se parte em duas e simula uma queda que não existiu.
    """
    inicio, fim = pico - dt.timedelta(150), pico + dt.timedelta(400)
    nomes = set()  # os comentários de edição registram cada mudança de título
    for q in _api(idioma, prop="revisions", titles=verbete, rvprop="comment", rvlimit=500,
                  rvdir="newer", rvstart=f"{inicio}T00:00:00Z", rvend=f"{fim}T00:00:00Z"):
        for pagina in q["pages"].values():
            for r in pagina.get("revisions", []):
                nomes.update(*MUDANCA.findall(r.get("comment", "")))
    nomes = sorted(n for n in nomes - {verbete}
                   if ":" not in n or n.split(":")[1].startswith(" "))  # fora rascunhos e páginas de usuário
    if not nomes:
        return []
    q = next(_api(idioma, titles="|".join(nomes[:50]), redirects=1))
    return sorted(r["from"] for r in q.get("redirects", []) if r["to"] == verbete)


def baixar_tudo(idioma="en"):
    verbetes = listar_verbetes(idioma)
    linhas, antigos = [], []
    for n, verbete in enumerate(verbetes, 1):
        serie = baixar_acessos(verbete, idioma)
        linhas += [(verbete, d, a) for d, a in serie]
        m = medir(_vetor(serie))
        if m["pico"] >= PICO_MINIMO[idioma] and m["base"] <= BASE_MAXIMA:
            for velho in titulos_antigos(verbete, m["data_pico"], idioma):
                antigos.append((verbete, velho))
                linhas += [(velho, d, a) for d, a in baixar_acessos(velho, idioma)]
        print(f"{n}/{len(verbetes)} {verbete}", flush=True)
    gravar_series(linhas, antigos, idioma)


def gravar_series(linhas, antigos, idioma="en"):
    with gzip.open(DADOS / f"acessos_{idioma}.csv.gz", "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["titulo", "data", "acessos"])
        w.writerows(linhas)
    with open(DADOS / f"titulos_antigos_{idioma}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["verbete", "titulo_antigo"])
        w.writerows(antigos)


# --------------------------------------------------------------------------
# Leitura e medidas básicas
# --------------------------------------------------------------------------

def _vetor(serie):
    """Vetor diário desde PRIMEIRO_DIA (NaN = sem dado) a partir de pares (data, acessos)."""
    v = np.full((ULTIMO_DIA - PRIMEIRO_DIA).days + 1, np.nan)
    for data, acessos in serie:
        v[(data - PRIMEIRO_DIA).days] = acessos
    return v


def ler_series(idioma="en"):
    """Dicionário verbete -> vetor diário, já somados os títulos antigos."""
    pares = {}
    with gzip.open(DADOS / f"acessos_{idioma}.csv.gz", "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            pares.setdefault(r["titulo"], []).append(
                (dt.date.fromisoformat(r["data"]), float(r["acessos"])))
    with open(DADOS / f"titulos_antigos_{idioma}.csv", encoding="utf-8", newline="") as f:
        antigos = [(r["verbete"], r["titulo_antigo"]) for r in csv.DictReader(f)]
    velhos = {velho for _, velho in antigos}
    series = {t: _vetor(p) for t, p in pares.items() if t not in velhos}
    for verbete, velho in antigos:
        if velho in pares and verbete in series:
            juntos = np.array([series[verbete], _vetor(pares[velho])])
            series[verbete] = np.where(np.isnan(juntos).all(axis=0), np.nan, np.nansum(juntos, axis=0))
    return series


def suavizar(v):
    """Média móvel centrada de JANELA dias; dia sem dado conta como zero."""
    return np.convolve(np.nan_to_num(v), np.ones(JANELA) / JANELA, mode="same")


def dias_ate(s, pico, nivel, passo):
    """Dias do pico até a curva cruzar `nivel`, para trás (-1) ou para a frente (+1)."""
    i = pico
    while 0 <= i < len(s) and s[i] > nivel:
        i += passo
    return abs(i - pico) if 0 <= i < len(s) else None


def medir(v):
    """Medidas da onda em torno do maior pico da média móvel."""
    s = suavizar(v)
    pico = int(np.argmax(s))
    altura = s[pico]
    antes = s[max(0, pico - 400):max(0, pico - 120)]
    m = {
        "pico": altura,
        "indice_pico": pico,
        "data_pico": PRIMEIRO_DIA + dt.timedelta(pico),
        "base": float(np.median(antes)) / altura if len(antes) > 60 and altura else 0.0,
        "sem_passado": not np.isnan(v[0]) and pico < 180,  # a série pública começa perto do pico
        "subida25": dias_ate(s, pico, altura * 0.25, -1),
        "queda25": dias_ate(s, pico, altura * 0.25, +1),
        "recuo": 0.0,    # maior queda temporária durante a subida
        "repique": 0.0,  # maior alta temporária durante a queda
    }
    if m["subida25"]:
        sobe = s[pico - m["subida25"]:pico + 1]
        m["recuo"] = float(np.max(np.maximum.accumulate(sobe) - sobe)) / altura
    if m["queda25"]:
        desce = s[pico:pico + m["queda25"] + 1]
        m["repique"] = float(np.max(desce - np.minimum.accumulate(desce))) / altura
    return m


def motivo_de_exclusao(m, idioma="en", so_ate_o_pico=False):
    """Primeiro critério numérico que o verbete não cumpre, ou texto vazio.

    Com `so_ate_o_pico`, usa apenas o que já se sabe no dia do pico. Serve para
    avaliar previsões sem escolher as modas pelo que aconteceu depois.
    """
    if m["pico"] < PICO_MINIMO[idioma]:
        return "pouca procura"
    if m["base"] > BASE_MAXIMA:
        return "já era procurado antes"
    if m["sem_passado"] or m["subida25"] is None:
        return "começou antes dos dados"
    if m["subida25"] < SUBIDA_MINIMA:
        return "salto de poucos dias"
    if m["recuo"] > RECAIDA_MAXIMA:
        return "mais de uma onda"
    if so_ate_o_pico:
        return ""
    if m["queda25"] is None or m["queda25"] > QUEDA_MAXIMA:
        return "não acabou em um ano"
    if m["repique"] > RECAIDA_MAXIMA:
        return "mais de uma onda"
    return ""


def observacoes():
    """Anotações manuais sobre as modas em inglês: lançamentos e ondas compartilhadas."""
    with open(DADOS / "observacoes_en.csv", encoding="utf-8", newline="") as f:
        return {r["verbete"]: r["tipo"] for r in csv.DictReader(f)}


def selecionar(series, idioma="en"):
    """Aplica os critérios, grava a triagem completa e devolve as modas escolhidas."""
    escolhidas = {}
    campos = ["verbete", "data_pico", "pico", "base", "subida25", "queda25", "recuo", "repique", "situacao"]
    with open(DADOS / f"triagem_{idioma}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(campos)
        for verbete, v in sorted(series.items()):
            m = medir(v)
            motivo = motivo_de_exclusao(m, idioma)
            w.writerow([verbete, m["data_pico"], round(m["pico"]), round(m["base"], 4),
                        m["subida25"] or "", m["queda25"] or "",
                        round(m["recuo"], 3), round(m["repique"], 3),
                        motivo or "selecionada"])
            if not motivo:
                escolhidas[verbete] = m
    return escolhidas


if __name__ == "__main__":
    if sys.argv[1:2] == ["baixar"]:
        baixar_tudo(sys.argv[2])
    for idioma in IDIOMAS:
        if (DADOS / f"acessos_{idioma}.csv.gz").exists():
            modas = selecionar(ler_series(idioma), idioma)
            print(f"{idioma}: {len(modas)} modas:", "; ".join(modas))
