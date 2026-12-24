# Sair de moda é mais contagioso do que entrar?

Uma moda é um fenômeno epidemiológico social: passa de pessoa para pessoa, cresce e some. Este repositório traz um modelo compartimental para a subida e a queda de modas, testado em modas reais da internet.

Trabalho final de 06280 Modelagem Matemático-Computacional Aplicada à Epidemiologia (UFRPE, 2026.2), professor Jones Albuquerque.
Autor: Victor Leite Malta da Silva.

**[Artigo em PDF](artigo/Artigo.pdf)** · [Resumo dos prompts de IA](PROMPTS.md) · [Demonstrações](docs/demonstracoes.md) · [Simulador](simulador/index.html)

## A pergunta

Uma moda acaba porque cada pessoa cansa sozinha, ou porque uns largam ao ver os outros largarem? E o que contagia mais: entrar ou sair?

![O modelo AED](figuras/figura1.png)

O modelo divide a população em **alheios**, **empolgados** e **desinteressados**. Entra-se na moda por contágio (β). Sai-se por cansaço (γ) ou imitando quem já saiu (ν). Com ν = 0, é o SIR clássico.

$$
\frac{da}{dt} = -\beta a e, \qquad
\frac{de}{dt} = \beta a e - \gamma e - \nu e d, \qquad
\frac{dd}{dt} = \gamma e + \nu e d
$$

**Teorema.** Em qualquer altura da curva, a queda é mais lenta que a subida se, e somente se, ν < β. Por isso, dentro do modelo, dá para comparar as duas forças só cronometrando a subida e a queda.

## A resposta

Medimos quantos dias cada moda levou de 25% do pico até o pico, e do pico de volta a 25%, nos acessos diários da Wikipédia.

| Wikipédia em | modas | queda mais lenta que a subida | queda ÷ subida (mediana) | acerto da regra |
|---|---|---|---|---|
| inglês | 29 | 28 (97%) | 2,2 | 86% |
| português | 10 | 6 (60%) | 2,5 | 30% |
| espanhol | 21 | 15 (71%) | 1,6 | 57% |
| alemão | 21 | 18 (86%) | 1,8 | 62% |
| francês | 20 | 16 (80%) | 2,1 | 65% |

**Na maioria das vezes, as modas caem mais devagar do que sobem.** Dentro do modelo, é um indício de que entrar contagia mais do que largar.

A regra é multiplicar por 2,2 os dias de subida para prever a queda, e "acerto" é errar no máximo por um fator de 2. Em inglês, sem escolher as modas pelo que aconteceu depois do pico, o acerto é de 79%. Nos outros idiomas ela vale pouco mais do que supor que a queda repete a subida.

Para conferir a fonte, medimos também as buscas no Google Trends por doze modas. Nove formam uma onda só, com começo e fim na janela lida, e em todas elas a queda é mais lenta.

O que não dá para concluir: que ninguém larga por imitação, ou o que vale para uma moda isolada. Estreias e notícias também deixam a subida mais curta. O artigo traz os testes que tentam derrubar o resultado.

![Modas reais](figuras/figura2.png)

## Como rodar

Precisa de Python 3.10 ou mais novo.

```bash
pip install -r requirements.txt
python codigo/rodar_tudo.py              # refaz tabelas, números e figuras (cerca de 1 minuto, sem internet)
python -m unittest discover testes -v    # confere o modelo, o teorema e as medidas
```

### Consultar uma moda

```bash
python codigo/moda.py "Labubu"
python codigo/moda.py "Labubu" --idioma pt
python codigo/moda.py "Fidget spinner" --ate 2017-06-15
```

O último comando finge que hoje é 15/06/2017 e prevê o que ainda não tinha acontecido:

```
Fidget spinner (Wikipédia en, até 15/06/2017)
pico: 25/05/2017, com 99.547 acessos por dia
agora: 61% do pico
subida de 25% até o pico: 27 dias
previsão: volta a 25% do pico perto de 23/07/2017 (metade das modas cai entre 04/07/2017 e 07/08/2017)
```

O dia real foi 19/07/2017. Nem sempre é tão perto: veja no artigo quando a regra falha.

### Simulador

Baixe o repositório e abra `simulador/index.html` no navegador. Dá para mexer em R₀, na imitação e na duração da subida, e comparar com as modas reais.

## O que tem aqui

| Pasta | Conteúdo |
|---|---|
| `artigo/` | artigo em PDF e Word, e os scripts que o montam com os números dos resultados |
| `codigo/modelo.py` | equações, Runge-Kutta próprio, solução analítica |
| `codigo/dados.py` | coleta na API da Wikimedia e critérios de seleção |
| `codigo/medidas.py` | tempos de subida e queda, testes estatísticos, robustez |
| `codigo/afericao.py` | modas sintéticas com resposta conhecida |
| `codigo/ajuste.py`, `codigo/previsao.py` | ajuste do modelo e regra de previsão |
| `codigo/figuras.py`, `codigo/rodar_tudo.py` | figuras e execução completa |
| `codigo/moda.py` | consulta de qualquer moda |
| `dados/` | acessos diários usados (cinco idiomas), o caso do Among Us, buscas no Google Trends, títulos antigos dos verbetes, triagem e anotações |
| `resultados/` | medidas de todas as modas e os números citados no artigo (`numeros.json`) |
| `docs/` | demonstrações completas |
| `testes/` | testes automáticos |

## Dados

Acessos diários à Wikipédia, obtidos em 20/12/2026 pela [API pública da Wikimedia](https://doc.wikimedia.org/generated-data-platform/aqs/analytics-api/) e publicados por ela em domínio público (CC0). Verbetes ligados a saúde, substâncias ou risco físico ficaram fora do escopo.

As buscas em `dados/google_trends.csv` são o índice de 0 a 100 do [Google Trends](https://trends.google.com), lido em 24/12/2026.

## Uso de IA

Este trabalho usou IA generativa (Claude Code, da Anthropic) na programação, na análise e na redação. O resumo dos prompts está em [PROMPTS.md](PROMPTS.md).
