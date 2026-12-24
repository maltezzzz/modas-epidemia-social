"""Monta o artigo (Artigo.docx) com os números de resultados/numeros.json.

    python artigo/montar_artigo.py

Nenhum resultado é digitado à mão: se a análise mudar, o texto muda junto. O PDF
é exportado pelo próprio Word (veja exportar_pdf.ps1).
"""

import csv
import json
from datetime import date
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt

from pecas import (CINZA, FINO, RAIZ, SEM_SERIFA, SERIFA, campo, derivada, doc, equacao, escrever, figura, fio,
                   fracao, funcao, indice, mi, milhar, mo, paragrafo, pct, secao, secao_titulo, tabela, topico, v)

REPOSITORIO = "https://github.com/maltezzzz/modas-epidemia-social"
TITULO = "Sair de moda é mais contagioso do que entrar? Um modelo compartimental testado em modas reais da internet"

# --------------------------------------------------------------------------
# Números usados no texto
# --------------------------------------------------------------------------

N = json.loads((RAIZ / "resultados" / "numeros.json").read_text(encoding="utf-8"))
en, en50, en75, duro = (N["assimetria_en"][k] for k in ("25%", "50%", "75%", "25%_sem_piso"))
regra, espelho, tipica, cedo = (N["previsao"][k] for k in (
    "regra da razão", "queda igual à subida", "duração típica", "modelo ajustado no início da queda"))
no_pico = N["previsao_conhecido_no_pico"]
piso, grupos, outros = N["labubu_piso"], N["subconjuntos"], N["outros_idiomas"]
janelas = [r["mais_lentas"] / r["modas"] for r in N["por_janela"] if r["janela"] != 7]
alturas = [r["mais_lentas"] for r in N["por_altura"] if r["altura"] <= 0.40]
sem_corte = next(r for r in N["sensibilidade"] if r["criterio"] == "SUBIDA_MINIMA" and r["valor"] == 7)
fora = {k: sum(o[k] for o in outros.values()) for k in ("modas", "lentas_25", "lentas_50", "acertos", "acertos_espelho")}
with open(RAIZ / "resultados" / "medidas_en.csv", encoding="utf-8") as f:
    MEDIDAS = {r["verbete"]: r for r in csv.DictReader(f)}
with open(RAIZ / "dados" / "triagem_en.csv", encoding="utf-8") as f:
    triagem = list(csv.DictReader(f))
spinner, disputa = MEDIDAS["Fidget spinner"], MEDIDAS["PewDiePie vs T-Series"]
expoente = int(f"{en['p_sinal']:.0e}".split("e")[1])
P_SINAL = f"{en['p_sinal'] / 10 ** expoente:.0f} × 10^{expoente}^".replace("-", "−")
SALTOS = sum(r["situacao"] == "salto de poucos dias" for r in triagem)
LANCAMENTOS = en["modas"] - grupos["sem_lancamentos"]["modas"]
google = {r["moda"]: r for r in N["google_trends"]}
validas = sorted(r["razao"] for r in google.values() if r["situacao"] == "ok")
assert validas[0] > 1 and len(validas) % 2  # o texto diz "em todas" e usa a mediana do meio
NOME = {"pt": "português", "es": "espanhol", "de": "alemão", "fr": "francês"}


def sintetica(p, altura="25%"):
    """Quedas mais lentas esperadas com R0 = 5 e imitação p."""
    return pct(next(r for r in N["afericao"] if r["r0"] == 5 and r["p"] == p)[f"mais_lentas_{altura}"])


def dias(r, coluna):
    return f"{float(r[coluna]):.0f}"


def de(r):
    """'17 de 18' a partir de um resumo."""
    return f"{r['queda_mais_lenta']} de {r['modas']}"


def parte(r):
    return pct(r["queda_mais_lenta"] / r["modas"])


def no_google(moda):
    """Razão nas buscas do Google, ou por que ela não pôde ser medida."""
    r = google[moda]
    return {"ok": v(r["razao"]), "mais de uma onda": "várias ondas", "não voltou a 25%": "não acabou"}[r["situacao"]]


# --------------------------------------------------------------------------
# Texto
# --------------------------------------------------------------------------

escrever(secao.header.paragraphs[0],
         "Trabalho final  |  06280 Modelagem Matemático-Computacional Aplicada à Epidemiologia  |  UFRPE, 2026.2",
         SEM_SERIFA, 8, CINZA)
rodape = secao.footer.paragraphs[0]
rodape.alignment = WD_ALIGN_PARAGRAPH.RIGHT
campo(rodape, "PAGE")

doc.add_paragraph(TITULO, style="Title")
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(1)
escrever(p, "**Victor Leite Malta da Silva**", SEM_SERIFA, 10.5)
p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(6)
escrever(p, "Bacharelado em Sistemas de Informação, Universidade Federal Rural de Pernambuco (UFRPE), Recife, Brasil. "
            f"Código, dados e prompts: [[{REPOSITORIO.removeprefix('https://')}|{REPOSITORIO}]]", SEM_SERIFA, 8.5, CINZA)

faixa_regra = f"{pct(no_pico['acertos'] / no_pico['modas'])} a {pct(regra['dentro_de_2x'])}"
resumo = paragrafo(
    "**Resumo.** Uma moda é um fenômeno epidemiológico social: passa de pessoa para pessoa, cresce e some. Pouco se "
    "testa como ela acaba: cada pessoa cansa sozinha ou larga porque os outros largaram? Propomos um modelo compartimental com três grupos (alheios, "
    "empolgados e desinteressados) em que se entra na moda por contágio e se sai por cansaço ou por imitação. "
    "Demonstramos que a forma da curva diz o que contagia mais: a queda é mais rápida que a subida se, e somente se, largar "
    "for mais contagioso do que entrar. Medimos os dois tempos em modas escolhidas por critérios fixos nos acessos diários "
    f"da Wikipédia. Em inglês, a queda foi mais lenta em {de(en)} modas (razão mediana "
    f"de {v(en['mediana'])}). Em português, espanhol, alemão e francês, foi mais lenta em {fora['lentas_25']} de "
    f"{fora['modas']}, e nas buscas do Google, nas {len(validas)} mensuráveis de {len(google)}. No modelo, é indício de que "
    "entrar contagia mais do que largar. Multiplicar por "
    f"{v(en['mediana'])} os dias de subida previu a queda com erro de até um fator de 2 em {faixa_regra} das modas em "
    f"inglês, mas em só {pct(fora['acertos'] / fora['modas'])} nos outros idiomas. O código é público e mede qualquer "
    "verbete da Wikipédia.", depois=4)
fio(resumo, "top")
abstract = paragrafo(
    "**Abstract.** _A fad is a social epidemic: it passes from person to person, grows and fades. How it ends, however, is "
    "rarely tested: does each person simply get tired, or do people quit because others quit? We propose a compartmental model with three groups (outsiders, enthusiasts and "
    "quitters) in which people join by contagion and leave through fatigue or imitation. We prove that the shape of the "
    "curve tells which force is more contagious: a fad falls faster than it rose if, and only if, quitting is more "
    "contagious than joining. We timed both phases in fads selected by fixed criteria from daily Wikipedia page views. In "
    f"English, the fall was slower in {en['queda_mais_lenta']} of {en['modas']} fads (median ratio "
    f"{en['mediana']:.1f}). In Portuguese, Spanish, German and French, it was slower in {fora['lentas_25']} of {fora['modas']}, and "
    f"in Google searches, in all {len(validas)} measurable fads out of {len(google)}. "
    "Within the model, this suggests joining is more contagious than quitting. "
    f"Multiplying the days of rise by {en['mediana']:.1f} predicted the fall within a factor of two for "
    f"{faixa_regra.replace(' a ', ' to ')} of the English fads, but for only {pct(fora['acertos'] / fora['modas'])} in the "
    "other languages. The code is public and measures any fad with a Wikipedia article._", depois=8)
fio(abstract, "bottom")

secao_titulo("Introdução")
paragrafo(
    "Em 10 de abril de 2017, o verbete sobre o fidget spinner recebia menos de 3 mil acessos por dia na Wikipédia em "
    "inglês. Em 25 de maio eram quase 100 mil. Um ano depois, pouco mais de mil. Gladwell chamou ondas assim de "
    "epidemias sociais: ideias e produtos passam de pessoa para pessoa até um ponto de virada^1^. A comparação é antiga "
    "na ciência. Em 1964, a _Nature_ publicou dois trabalhos que levaram a matemática das epidemias para fora da "
    "biologia, um sobre a transmissão de ideias^2^ e outro sobre boatos^3^. Os modelos compartimentais, que dividem a "
    "população em grupos e descrevem a passagem de um para outro^4,5^, já foram usados para estudar a difusão dos "
    "diagramas de Feynman entre físicos^6^, desafios online^7^ e redes sociais^8^.")
paragrafo(
    "Esses trabalhos discordam sobre o fim da onda. No modelo clássico, cada um sai por conta própria, em ritmo "
    "constante^4^. Nos modelos de boato, quem espalha para ao encontrar quem já conhece a história^3^, e versões "
    "posteriores somam a isso o esquecimento espontâneo^9^. Cannarella e Spechler supuseram que só se abandona uma rede "
    "social por contato com quem já abandonou, e com isso previram em 2014 que o Facebook encolheria rapidamente nos anos "
    "seguintes^8^, o que não aconteceu. O modo de sair muda a previsão.")
paragrafo(
    "Largar uma moda contagia mais do que entrar nela? A pergunta tem uso prático: quem vende o produto da moda precisa "
    "saber quanto tempo resta, e isso depende de as pessoas saírem uma a uma ou em debandada. Aqui juntamos os dois "
    "mecanismos em um só modelo, demonstramos que eles deixam marcas diferentes na forma da curva e procuramos essa marca "
    "em modas reais. O código que acompanha o artigo serve para três coisas: simular o modelo, medir a subida e a queda de "
    "qualquer moda que tenha verbete na Wikipédia e estimar quando o interesse vai acabar.")

secao_titulo("Resultados")
topico("Um modelo com duas formas de sair.",
       "A população se divide em alheios (_a_), que ainda não entraram na moda, empolgados (_e_), que estão nela e a "
       "espalham, e desinteressados (_d_), que já a largaram (Fig. 1a). Em frações da população, com _a_ + _e_ + _d_ = 1:")
contagio, imitacao = mi("β") + mi("a") + mi("e"), mi("ν") + mi("e") + mi("d")
equacao(1, derivada("a") + mo("=") + mo("−") + contagio,
        derivada("e") + mo("=") + contagio + mo("−") + mi("γ") + mi("e") + mo("−") + imitacao,
        derivada("d") + mo("=") + mi("γ") + mi("e") + mo("+") + imitacao)
paragrafo(
    "O contágio _β_ é o ritmo em que empolgados atraem alheios. O cansaço _γ_ é o ritmo em que cada um larga a moda por "
    "conta própria. A imitação _ν_ é o ritmo em que se larga porque outros já largaram. Com _ν_ = 0, o modelo é o SIR de "
    "Kermack e McKendrick^4^. A moda só decola se _R_₀ = _β_/_γ_, quantas pessoas cada empolgado atrai no começo, "
    "for maior que 1. A imitação não entra nessa conta: não impede a moda de nascer, só reduz o pico e o alcance.")
topico("A forma da curva diz o que contagia mais.",
       "O resultado central é um teorema (Métodos): em qualquer altura da curva, a queda é mais lenta que a subida se "
       "_ν_ < _β_, igual se _ν_ = _β_ e mais rápida se _ν_ > _β_ (Fig. 1b). A ideia é simples. Entrar transforma alheios "
       "em empolgados por contato, e imitar transforma empolgados em desinteressados também por contato. Quando as duas "
       "forças empatam, a saída é a entrada vista de trás para a frente, e a curva fica simétrica. Quando uma é maior, o "
       "lado dela fica mais íngreme. O valor de _R_₀, o tamanho da população e a unidade de tempo não mudam o sinal "
       "(Fig. 1c), e o resultado vale tanto para o número de pessoas na moda quanto para o de recém-chegados. Não "
       "encontramos esse enunciado nos trabalhos consultados.")
paragrafo(
    "Com isso, basta cronometrar a subida e a queda, sem ajustar parâmetro nenhum. É uma vantagem, porque ajustar o "
    "modelo a uma curva só é pouco confiável. No caso do Labubu, o _R_₀ ajustado cai de "
    f"{v(piso['constante']['r0'])} para {v(piso['residual']['r0'])} só por mudar a forma de tratar a procura que sobra "
    f"depois da moda, com erro quase igual ({pct(piso['constante']['erro'])} e {pct(piso['residual']['erro'])}).")
figura(1, "**O modelo AED e o teste da assimetria.** **a**, Os três grupos e as passagens entre eles. **b**, Curvas do "
          "modelo com _R_₀ = 5, alinhadas no pico e com a mesma duração de subida. **c**, Razão entre a duração da queda e a "
          "da subida, medidas a 25% do pico. A linha grossa é a razão mediana das modas em inglês, e a faixa "
          "hachurada vai do primeiro ao terceiro quartil.",
       "Diagrama dos três grupos do modelo, curvas com queda mais lenta, igual e mais rápida que a subida, e mapa da razão "
       "entre queda e subida conforme R0 e a força da imitação.")

topico("Em inglês, as modas caem mais devagar do que sobem.",
       "Usamos os acessos diários aos verbetes que a Wikipédia em inglês lista como modas dos anos 2010 e 2020. De "
       f"{len(triagem)} verbetes, {en['modas']} passaram em critérios fixos: procura relevante, pouca procura anterior, "
       "subida de mais de uma semana, fim em até um ano e uma só onda (Métodos). Medimos quantos dias cada moda levou de 25% "
       f"do pico até o pico, e do pico de volta a 25%. Em {en['queda_mais_lenta']} das {en['modas']} a queda foi mais lenta "
       f"(teste do sinal, _p_ = {P_SINAL}). A razão mediana entre queda e subida foi {v(en['mediana'])} (intervalo de 95%: "
       f"{v(en['ic95'][0])} a {v(en['ic95'][1])}; Fig. 2 e Tabela 1). O fidget spinner, por exemplo, subiu em "
       f"{dias(spinner, 'subida_25%')} dias e caiu em {dias(spinner, 'queda_25%')}. A exceção é PewDiePie vs T-Series, a "
       "disputa de dois canais pelo maior número de inscritos do YouTube: subiu por "
       f"{dias(disputa, 'subida_25%')} dias e caiu em {dias(disputa, 'queda_25%')}, quando o resultado se definiu, em "
       "abril de 2019.")
topico("O resultado resiste a outras escolhas, às vezes mais fraco.",
       "A Tabela 2 muda uma escolha por vez. A queda continua mais lenta na maioria das modas, mas "
       f"nem sempre em {de(en)}: com outras médias móveis, a parcela fica entre {pct(min(janelas))} e {pct(max(janelas))}. "
       "Só um critério é indispensável, exigir uma subida maior que a janela da média móvel. Sem ele entram saltos de um "
       "dia, que a média transforma em subidas de quase uma semana, e o padrão some.")
tabela(["mudança", "queda mais lenta"], [
    ["nenhuma (critérios do artigo)", de(en)],
    ["média móvel de 3 a 15 dias, no lugar de 7", f"{pct(min(janelas))} a {pct(max(janelas))}"],
    ["medida entre 10% e 40% do pico, no lugar de 25%", f"{min(alturas)} a {max(alturas)} de {en['modas']}"],
    ["sem a procura de antes da moda e a que sobrou depois", de(duro)],
    [f"sem os {LANCAMENTOS} lançamentos com data marcada (filmes, jogos, séries e um clipe)", de(grupos["sem_lancamentos"])],
    ["sem as modas que pegaram carona em outra, como o doce dalgona, de Round 6", de(grupos["sem_ondas_repetidas"])],
    ["só verbetes que já tinham leitores dois meses antes da onda", de(grupos["verbetes_antigos"])],
    ["aceitando subidas menores que a janela da média móvel", f"{sem_corte['mais_lentas']} de {sem_corte['modas']}"],
], [11.5, 3.5], "**Tabela 2.** O que acontece com o resultado em inglês quando uma escolha muda.")
figura(2, f"**Modas reais em inglês.** **a**, Fidget spinner e o modelo sem imitação ajustado até 25% do pico (_R_₀ = "
          f"{v(N['fidget_spinner']['r0'])}; erro típico de {pct(N['fidget_spinner']['erro'])}; tracejado: extrapolação). "
          "**b**, Cada moda com o pico em 100% e a subida com duração 1. **c**, Dias de subida e de queda. Acima da linha "
          "tracejada a queda é mais lenta, o que no modelo indica que entrar contagia mais do que largar.",
       "Curva do fidget spinner com o modelo ajustado, curvas das modas na mesma escala com a mediana, e gráfico de dias de "
       "subida contra dias de queda.")
nomes = {"Pokémon Go": "Pokémon Go", "Fidget spinner": "fidget spinner", "Fortnite": "Fortnite",
         "PewDiePie vs T-Series": "PewDiePie vs T-Series", "Fall Guys": "Fall Guys", "Clubhouse (app)": "Clubhouse",
         "Non-fungible token": "NFT", "Squid Game": "Round 6", "Barbenheimer": "Barbenheimer",
         "Dubai chocolate": "chocolate de Dubai", "Labubu": "Labubu"}
MESES = "jan fev mar abr mai jun jul ago set out nov dez".split()
MESES_LONGOS = "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split()
linhas = []
for k in sorted(nomes, key=lambda k: MEDIDAS[k]["data_pico"]):
    r = MEDIDAS[k]
    d, r0 = date.fromisoformat(r["data_pico"]), float(r["r0_equivalente"])
    linhas.append([nomes[k], f"{MESES[d.month - 1]} {d.year}", milhar(float(r["acessos_no_pico"])),
                   dias(r, "subida_25%"), dias(r, "queda_25%"), v(float(r["razao_25%"])), no_google(k),
                   "não há" if r0 != r0 else v(r0)])
tabela(["moda", "pico", "acessos por dia no pico", "dias de subida", "dias de queda", "queda ÷ subida", "a mesma razão no Google",
        "_R_₀ equiv."], linhas, [3.6, 1.5, 2.6, 1.7, 1.7, 1.8, 2.5, 1.6],
       f"**Tabela 1.** Onze das {en['modas']} modas em inglês. A coluna do Google traz a razão nas buscas do mundo inteiro. O "
       "_R_₀ equivalente daria a mesma razão se ninguém imitasse o abandono. Ele usa só os dois tempos, por isso difere do _R_₀ "
       "da Fig. 2a, ajustado à curva inteira. A lista completa está no repositório.")

topico("O teste funciona no conjunto, não moda a moda.",
       "Geramos modas sintéticas com imitação conhecida e ruído parecido com o real, e passamos todas pela mesma triagem "
       "e pela mesma medida (Fig. 3a). A 75% do pico o teste vira cara ou coroa, porque o ruído decide onde fica o topo. A "
       "25% o caso sem imitação aparece com clareza. Com _R_₀ = 5, espera-se queda mais lenta em "
       f"{sintetica(0, '75%')}, {sintetica(0, '50%')} e {sintetica(0)} das modas nas alturas de 75%, 50% e 25%, e nas modas em "
       f"inglês foram {parte(en75)}, {parte(en50)} e {parte(en)}. Com imitação de metade da força do contágio, a última cairia "
       f"para {sintetica(0.5)}. Uma moda isolada, porém, diz pouco: mesmo com _ν_ = 1,5_β_, {sintetica(1.5)} das curvas "
       "sintéticas ainda caem mais devagar do que sobem.")
figura(3, "**Aferição e previsão em inglês.** **a**, Modas com queda mais lenta que a subida, medidas a 75%, 50% e 25% do "
          "pico: esperado em curvas sintéticas (linhas) e observado (losangos, com intervalo de 95%). **b**, Previsão "
          "dos dias entre o pico e 25% dele, uma moda de fora por vez. Cada ponto é uma moda, o traço é a mediana e a faixa "
          "cinza vai da metade ao dobro do valor real.",
       "Porcentagem de quedas mais lentas em modas sintéticas e reais conforme a força da imitação, e comparação de quatro "
       "métodos de previsão.")
topico("Quanta imitação cabe nos dados em inglês.",
       f"Se ninguém imita o abandono, a razão mediana de {v(en['mediana'])} corresponde a _R_₀ = "
       f"{v(N['r0_equivalente']['mediana'])}, ou a cerca de {v(N['r0_descontado_o_ruido'])} descontado o efeito do ruído sobre "
       "a medida. Com imitação, seria preciso um _R_₀ maior para dar a mesma razão. Com _R_₀ = 20, _ν_ seria "
       f"{pct(N['imitacao_maxima']['20'])} de _β_ para a moda mediana, {pct(N['imitacao_maxima_ic']['20'])} no limite inferior "
       f"do intervalo e {pct(N['imitacao_maxima_sem_piso']['20'])} descontando a procura residual. A razão também sugere o que "
       "o acesso representa: se só os recém-chegados consultassem a página, ela ficaria abaixo de "
       f"{v(N['maior_razao_so_novos'])}. Quem já está na moda parece continuar procurando.")

topico("Nos outros idiomas o padrão se repete, com sinal mais fraco.",
       "Repetimos a medida nas versões dos mesmos verbetes em quatro idiomas, sem mudar os critérios (Tabela 3). A queda foi "
       f"mais lenta em {fora['lentas_25']} de {fora['modas']} casos ({pct(fora['lentas_25'] / fora['modas'])}), com razão mediana "
       f"entre {v(min(o['mediana'] for o in outros.values()))} e {v(max(o['mediana'] for o in outros.values()))}. Parte das "
       "exceções tem data para acabar: Three Lions, hino da torcida inglesa de futebol, é exceção em três idiomas e some com o "
       "torneio, The Eras Tour, em português, acompanha os shows no Brasil, e o suéter de Natal, em francês, some com a "
       "festa. Essa leitura foi feita depois de ver os resultados e não explica todas.")
topico("Nas buscas do Google o padrão também aparece.",
       "O acesso à Wikipédia poderia ter um jeito próprio de subir e cair. Para conferir, medimos no Google Trends as buscas "
       f"pelas onze modas da Tabela 1, no mundo inteiro, e por Among Us, no Brasil. Das {len(google)}, {len(validas)} cumprem os "
       "critérios de forma da onda (Métodos), e em todas elas a queda é mais lenta, com razão mediana de "
       f"{v(validas[len(validas) // 2])}. As outras três não servem para a medida: Fortnite não voltou a 25% do pico na janela lida, e NFT e "
       "PewDiePie vs T-Series tiveram mais de uma onda. Como são as mesmas modas, isso confirma a fonte, mas não aumenta a "
       "amostra.")
caso = N["caso_among_us"]
dia = date.fromisoformat(caso["data_pico"])
topico("Um caso escolhido pelo autor: Among Us.",
       f"Fora da amostra, medimos o jogo Among Us na Wikipédia em português. O interesse subiu em {caso['subida']:.0f} dias, "
       f"chegou ao pico em {dia.day} de {MESES_LONGOS[dia.month - 1]} de {dia.year}, com {milhar(caso['acessos_no_pico'])} acessos "
       f"por dia, e levou {caso['queda']:.0f} dias para cair a 25% (razão de {v(caso['razao'])}). Nas "
       f"buscas do Google no Brasil o desenho é o mesmo: {google['Among Us']['subida']:.0f} dias de subida e "
       f"{google['Among Us']['queda']:.0f} de queda. O comentário é do autor, que "
       "viveu essa moda: ela chegou até ele pelo YouTube, com streamers jogando, e as pessoas à sua volta largaram porque "
       "enjoaram. Para ele, ter subido rápido e caído devagar combina com o que viu. No modelo, é a saída por cansaço, não por "
       "imitação. Já os streamers falam com muita gente de uma vez, um empurrão que o modelo não tem e que ajuda a explicar uma "
       "subida tão curta. O caso foi escolhido por ser nítido: ilustra o padrão, não o testa.")
topico("Para que serve: prever o fim.",
       "No modelo, a razão entre queda e subida não depende da velocidade da moda. Isso sugere uma regra: multiplicar os "
       f"dias de subida por {v(en['mediana'])}. Prevendo cada moda em inglês com a razão das outras, o erro típico foi um fator "
       f"de {v(regra['fator_mediano'])}, e {pct(regra['dentro_de_2x'])} das previsões erraram no máximo por um fator de 2 (Fig. "
       f"3b). Por essa medida, a cópia da subida, que supõe uma queda igual a ela, acerta {pct(espelho['dentro_de_2x'])}, e usar a duração típica "
       f"das outras modas, {pct(tipica['dentro_de_2x'])}. Ajustar o modelo sem imitação aos primeiros dias de queda acerta "
       f"{pct(cedo['dentro_de_2x'])}, provavelmente porque nesse ponto a curva ainda diz pouco sobre o ritmo do cansaço.")
paragrafo(
    f"Há dois descontos. Os {pct(regra['dentro_de_2x'])} favorecem a regra, porque a seleção já descartou modas que não "
    "acabaram ou que voltaram a crescer, o que não se sabe no dia do pico. Contando todas as que pareciam modas naquele dia, a "
    f"regra acerta {no_pico['acertos']} de {no_pico['modas']} ({pct(no_pico['acertos'] / no_pico['modas'])}), e a cópia da "
    f"subida, {no_pico['acertos_espelho']}. E a vantagem encolhe fora do inglês: a razão de {v(en['mediana'])} acertou "
    f"{fora['acertos']} de {fora['modas']} casos ({pct(fora['acertos'] / fora['modas'])}), contra {fora['acertos_espelho']} "
    f"({pct(fora['acertos_espelho'] / fora['modas'])}) da cópia da subida.")
linhas = [["inglês", str(en["modas"]), f"{en50['queda_mais_lenta']} ({parte(en50)})", f"{en['queda_mais_lenta']} ({parte(en)})",
           f"{v(en['mediana'])} ({v(en['ic95'][0])} a {v(en['ic95'][1])})", pct(regra["dentro_de_2x"]),
           pct(espelho["dentro_de_2x"])]]
for k, o in outros.items():
    n = o["modas"]
    linhas.append([NOME[k], str(n), f"{o['lentas_50']} ({pct(o['lentas_50'] / n)})", f"{o['lentas_25']} ({pct(o['lentas_25'] / n)})",
                   f"{v(o['mediana'])} ({v(o['ic95'][0])} a {v(o['ic95'][1])})", pct(o["acertos"] / n),
                   pct(o["acertos_espelho"] / n)])
tabela(["Wikipédia em", "modas", "queda mais lenta a 50%", "queda mais lenta a 25%", "razão mediana (IC 95%)",
        "acerto da regra", "acerto da cópia da subida"], linhas, [2.1, 1.3, 2.7, 2.7, 3.6, 2.1, 2.5],
       "**Tabela 3.** O teste e a regra em cinco idiomas. Acerto: previsão com erro de no máximo um fator de 2. Fora do inglês, "
       "a regra usa a razão aprendida em inglês.")

secao_titulo("Discussão")
paragrafo(
    "Nos cinco idiomas, as modas se comportam, na maioria, como se entrar contagiasse mais do que largar. Elas não precisam "
    "de debandada para acabar: a moda enjoa, e basta o cansaço de cada um. Por isso costumam demorar mais para sumir do que "
    "levaram para aparecer. O sinal é mais fraco fora do inglês. Isso cabe em um _R_₀ menor, em alguma imitação ou em ondas mais presas a "
    "eventos, e estes dados não separam as três hipóteses.")
paragrafo(
    f"O _R_₀ equivalente, de {v(N['r0_equivalente']['quartis'][0])} a {v(N['r0_equivalente']['quartis'][1])} na metade "
    "central das modas em inglês, fica acima da faixa de 1,9 a 2,5 que Kucharski estimou em quatro desafios online de 2014 e "
    "2015, supondo que a busca mede só os recém-chegados^7^. O teorema ajuda a reler trabalhos anteriores. Nos valores que "
    "Cannarella e Spechler ajustaram ao MySpace^8^, _ν_ (0,027) é menor que _β_ (0,060): mesmo em um modelo em que só se sai "
    "por imitação, entrar contagiava mais, e a queda prevista dura 1,9 vez a subida. Já nos modelos de boato^3,9^, em que "
    "também se para ao encontrar outro empolgado, a conta equivale a um SIR com _R_₀ menor, e a queda é sempre mais lenta. O "
    "teorema, portanto, só distingue a imitação de quem já largou.")
paragrafo(
    "A assimetria é um indício, não uma prova. Um empurrão externo na subida, como uma estreia ou uma notícia, pode deixar a "
    "queda mais lenta mesmo que largar contagie mais. Fãs que demoram a cansar fazem o mesmo, como na memória coletiva, que "
    "decai rápido no começo e devagar depois^10^. Acesso à Wikipédia e busca no Google medem curiosidade, não compra. A triagem é automática e "
    f"deixou de fora {SALTOS} saltos de poucos dias, típicos de notícia^11^, e as modas não são independentes entre si nem "
    "entre idiomas. Por fim, o modelo supõe ritmos constantes: disputas, shows e estreias com data marcada escapam dele.")
paragrafo(
    "O código é relevante por três motivos. Primeiro, responde a uma pergunta prática com dado público: com o nome de um "
    "verbete, mostra em que fase a moda está e, em inglês, estima até quando o interesse dura, o que ajuda quem precisa "
    "decidir se ainda vale comprar estoque. Segundo, mostra que um modelo compartimental pode ser testado fora da área da "
    "saúde com o mesmo cuidado: primeiro em curvas com resposta conhecida, depois em dados reais, relatando também onde a "
    "regra falha. Terceiro, é reprodutível: um comando refaz tabelas, figuras e números em cerca de um minuto, e testes "
    "automáticos conferem o teorema e a solução numérica.")

secao_titulo("Métodos")
topico("Dados.",
       "Acessos diários de leitores humanos, de 1/7/2015 a 18/12/2026, pela API pública da Wikimedia^12^. O quadro de partida "
       "são as categorias “2010s fads and trends” e “2020s fads and trends” da Wikipédia em inglês (330 verbetes em "
       "20/12/2026), menos 25 ligados a saúde, substâncias ou risco físico, fora do escopo. Quando a página mudou de nome no "
       "meio da onda, somamos os acessos dos títulos antigos, para não criar quedas falsas. As buscas do Google Trends^13^ foram "
       "lidas em 24/12/2026 pelo nome da moda, em índice de 0 a 100, diário ou, para Fortnite e chocolate de Dubai, semanal. "
       "Como o índice é relativo e a janela é curta, valem nelas só os critérios de subida, queda e repique.")
topico("Seleção e medida.",
       "Sobre a média móvel de 7 dias, exigimos pico de ao menos 1.000 acessos por dia (100 fora do inglês), procura "
       "anterior abaixo de 10% do pico, mais de 7 dias de 25% até o pico, volta a 25% em até 365 dias e nenhum repique "
       "maior que 25% do pico dentro da onda. Os tempos são interpolados entre dias. A altura de 25% foi escolhida durante a "
       "exploração, por ficar abaixo do ruído do topo e acima da procura que sobra. O teste do sinal é bilateral. Os "
       "intervalos da razão mediana vêm de 20 mil reamostragens, e os da Fig. 3a são de Wilson.")
topico("Solução e demonstração.",
       "As curvas e as modas sintéticas vêm de uma implementação própria de Runge-Kutta de quarta ordem, conferida com o LSODA "
       "do SciPy, que faz os ajustes, e com a solução exata do caso _ν_ = _β_. As razões teóricas usam a solução analítica. "
       "Seja _u_ = −ln _a_ a exposição acumulada, que só cresce, pois d_u_/d_t_ = _βe_. Com _p_ = _ν_/_β_, _R_₀ > 1 e quase "
       "todos alheios no começo, d_d_/d_u_ = (_γ_ + _νd_)/_β_ dá")
UM, DOIS = "<mn>1</mn>", "<mn>2</mn>"
equacao(2, mi("e") + mo("(") + mi("u") + mo(")") + mo("=") + UM + mo("−") + funcao("exp", mo("−") + mi("u")) + mo("−") +
        fracao(funcao("exp", mi("p") + mi("u")) + mo("−") + UM, mi("p") + indice("R", 0)))
paragrafo(
    "A curva passa por uma mesma altura em _u_₁, na subida, e em _u_₂, na queda. Como d_e_/d_t_ = _βe_ · _e_′(_u_), basta o "
    "sinal de _S_ = _e_′(_u_₁) + _e_′(_u_₂): se for positivo, a subida é mais íngreme. Eliminando _R_₀ com _e_(_u_₁) = "
    "_e_(_u_₂) e fazendo Δ = _u_₂ − _u_₁:", depois=3)


def colchete(x):
    return f'<mfenced open="[" close="]"><mrow>{x}</mrow></mfenced>'


equacao(3, mi("S") + mo("=") +
        colchete(funcao("exp", mo("−") + indice("u", 1)) + mo("−") + funcao("exp", mo("−") + indice("u", 2))) +
        colchete(funcao("coth", fracao(mi("Δ"), DOIS)) + mo("−") + mi("p") + FINO +
                 funcao("coth", fracao(mi("p") + mi("Δ"), DOIS))))
paragrafo(
    "Como _x_ coth(_x_Δ/2) cresce com _x_, e tende a 2/Δ em zero, _S_ é positivo se _p_ < 1, nulo se _p_ = 1 e negativo se "
    "_p_ > 1. O repositório traz a versão para recém-chegados (_ae_) e as demais contas.")
topico("Aferição, ajuste e previsão.",
       "Para cada par (_R_₀, _ν_/_β_) geramos 1.500 modas com velocidade sorteada (1/_β_ de 2 a 12 dias), procura residual de "
       "3% do pico e ruído em escala logarítmica, com desvio de 0,25 e correlação de 0,7 entre dias seguidos (quartil superior "
       "das reais). O ajuste usa mínimos quadrados em log, com _ν_ = 0 e quatro parâmetros. A previsão "
       "pelo modelo só usa os dados até a curva cair a 80% do pico. Quando ela não chega a 25%, conta como erro.")
topico("Uso de inteligência artificial.",
       "Este trabalho usou IA generativa (Claude Code, da Anthropic) na programação, na análise e na redação. O autor definiu "
       "o tema e o escopo, tomou a decisão final sobre a pergunta, o modelo, os dados, a seleção e a medida, escolheu e comentou "
       f"o caso do Among Us e responde pelo conteúdo. O resumo dos prompts está em [[PROMPTS.md|{REPOSITORIO}/blob/main/PROMPTS.md]], no repositório.")

secao_titulo("Disponibilidade de dados e código")
paragrafo(f"Código, dados, figuras, testes, prompts e simulador interativo: [[{REPOSITORIO}]]. "
          "O autor declara não ter conflito de interesses.")

secao_titulo("Referências")
doc.paragraphs[-1].paragraph_format.page_break_before = True
for i, r in enumerate([
    "Gladwell, M. _The Tipping Point: How Little Things Can Make a Big Difference_ (Little, Brown, 2000).",
    "Goffman, W. & Newill, V. A. Generalization of epidemic theory: an application to the transmission of ideas. "
    "_Nature_ **204**, 225-228 (1964).",
    "Daley, D. J. & Kendall, D. G. Epidemics and rumours. _Nature_ **204**, 1118 (1964).",
    "Kermack, W. O. & McKendrick, A. G. A contribution to the mathematical theory of epidemics. _Proc. R. Soc. Lond. A_ "
    "**115**, 700-721 (1927).",
    "Keeling, M. J. & Rohani, P. _Modeling Infectious Diseases in Humans and Animals_ (Princeton Univ. Press, 2008).",
    "Bettencourt, L. M. A., Cintrón-Arias, A., Kaiser, D. I. & Castillo-Chávez, C. The power of a good idea: quantitative "
    "modeling of the spread of ideas from epidemiological models. _Physica A_ **364**, 513-536 (2006).",
    "Kucharski, A. J. Modelling the transmission dynamics of online social contagion. Preprint em "
    "[[arXiv:1602.00248|https://arxiv.org/abs/1602.00248]] (2016).",
    "Cannarella, J. & Spechler, J. A. Epidemiological modeling of online social network dynamics. Preprint em "
    "[[arXiv:1401.4208|https://arxiv.org/abs/1401.4208]] (2014).",
    "Nekovee, M., Moreno, Y., Bianconi, G. & Marsili, M. Theory of rumour spreading in complex social networks. _Physica A_ "
    "**374**, 457-470 (2007).",
    "Candia, C., Jara-Figueroa, C., Rodriguez-Sickert, C., Barabási, A.-L. & Hidalgo, C. A. The universal decay of "
    "collective memory and attention. _Nat. Hum. Behav._ **3**, 82-91 (2019).",
    "Crane, R. & Sornette, D. Robust dynamic classes revealed by measuring the response function of a social system. _Proc. "
    "Natl Acad. Sci. USA_ **105**, 15649-15653 (2008).",
    "Wikimedia Foundation. Pageviews API. [[https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/]] (acesso "
    "em dez. 2026).",
    "Google. Google Trends. [[https://trends.google.com]] (acesso em dez. 2026).",
], 1):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent, p.paragraph_format.first_line_indent = Cm(0.6), Cm(-0.6)
    p.paragraph_format.space_after, p.paragraph_format.line_spacing = Pt(1.5), 1.0
    p.paragraph_format.tab_stops.add_tab_stop(Cm(0.6))
    escrever(p, f"{i}.\t{r}", SERIFA, 8.5)

doc.core_properties.title = TITULO
doc.core_properties.author = "Victor Leite Malta da Silva"
doc.core_properties.language = "pt-BR"
destino = Path(__file__).resolve().parent / "Artigo.docx"
doc.save(destino)
print("gravado", destino)
