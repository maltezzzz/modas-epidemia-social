# Demonstrações

Todas as contas abaixo são conferidas numericamente em `testes/test_tudo.py`. A letra $e$ é a fração de empolgados; a exponencial aparece sempre como $\exp$.

## 1. O modelo resolvido pela exposição acumulada

$$
\frac{da}{dt} = -\beta a e, \qquad
\frac{de}{dt} = \beta a e - \gamma e - \nu e d, \qquad
\frac{dd}{dt} = \gamma e + \nu e d, \qquad a + e + d = 1
$$

No começo quase todos são alheios ($a \approx 1$) e ninguém largou ainda ($d = 0$).

Defina a exposição acumulada $u = -\ln a$. Ela só cresce, porque $du/dt = \beta e$, então serve de relógio. Dividindo $dd/dt$ por $du/dt$:

$$
\frac{dd}{du} = \frac{\gamma + \nu d}{\beta}
\quad\Longrightarrow\quad
d(u) = \frac{\exp(pu) - 1}{p R_0},
\qquad
e(u) = 1 - \exp(-u) - \frac{\exp(pu) - 1}{p R_0}
$$

com $R_0 = \beta/\gamma$ e $p = \nu/\beta$. Quando $p \to 0$, $d(u) = u/R_0$, que é o SIR clássico.

A função $e(u)$ é côncava, vale zero em $u = 0$ e tem inclinação inicial $1 - 1/R_0$. Daí saem quatro fatos:

1. **Limiar.** A moda só decola se $R_0 > 1$. A imitação $\nu$ não aparece nessa condição: ela não impede a moda de nascer.
2. **Pico.** $e'(u) = 0$ em $u^* = \ln R_0/(1+p)$, quando ainda restam $a^* = R_0^{-1/(1+p)}$ alheios.
3. **Fim.** A moda termina em $u_\infty$, a segunda raiz de $e(u) = 0$. Com $p = 0$ isso dá a relação clássica $z = 1 - \exp(-R_0 z)$, em que $z$ é a fração alcançada.
4. **A imitação encolhe a moda.** Para cada $u > 0$, $(\exp(pu)-1)/p$ cresce com $p$. Logo $e(u)$ diminui, o pico fica mais baixo e $u_\infty$ chega antes: menos gente entra na moda.

## 2. Teorema da assimetria

> Em qualquer altura da curva, a queda é mais lenta que a subida se $\nu < \beta$, igual se $\nu = \beta$ e mais rápida se $\nu > \beta$.

Tome uma altura $h$ entre zero e o pico. A curva passa por ela duas vezes: na subida, em $u_1$, e na queda, em $u_2 > u_1$. Como $de/dt = \beta e\, e'(u)$ e o valor de $e$ é o mesmo nos dois instantes, basta comparar $e'(u_1)$ com $-e'(u_2)$, ou seja, saber o sinal da soma $S = e'(u_1) + e'(u_2)$.

A derivada é $e'(u) = \exp(-u) - \exp(pu)/R_0$. De $e(u_1) = e(u_2)$ vem

$$
\frac{1}{R_0} = \frac{p\,[\exp(-u_1) - \exp(-u_2)]}{\exp(pu_2) - \exp(pu_1)}
$$

Substituindo, com $\Delta = u_2 - u_1$:

$$
S = \big[\exp(-u_1) + \exp(-u_2)\big] - \frac{\exp(pu_1) + \exp(pu_2)}{R_0}
  = \big[\exp(-u_1) - \exp(-u_2)\big]\left[\coth\frac{\Delta}{2} - p\coth\frac{p\Delta}{2}\right]
$$

O primeiro fator é positivo. A função $x \coth(x\Delta/2)$ cresce com $x > 0$ e tende a $2/\Delta$ quando $x \to 0$, o que cobre o SIR ($p = 0$). Então o colchete é positivo se $p < 1$, nulo se $p = 1$ e negativo se $p > 1$. $\blacksquare$

A conta supõe $R_0 > 1$, para existir uma onda, e vale para as alturas pelas quais a curva passa duas vezes, isto é, acima do valor inicial de $e$.

**Consequência para os tempos.** O tempo gasto entre a altura $h$ e o pico é a soma de $dy/|de/dt|$ ao longo das alturas $y$. Se em toda altura a queda é mais lenta, a queda inteira dura mais. Então medir quanto tempo a curva leva de 25% do pico até o pico, e de volta, revela o sinal de $\beta - \nu$.

**O que não importa.** O valor de $R_0$, o tamanho da população, a unidade de tempo e a altura escolhida não mudam o sinal.

**Outras condições iniciais.** Se uma fração $d_0$ já largou no começo, $\gamma + \nu d = (\gamma + \nu d_0)\exp(pu)$ e

$$
e(u) = C - a_0 \exp(-u) - G \exp(pu), \qquad G = \frac{\gamma + \nu d_0}{\nu}
$$

com $C$ constante. A prova só usa essa forma, então continua valendo, inclusive com $\gamma = 0$, que é o modelo de Cannarella e Spechler para redes sociais. Com os valores que eles ajustaram ao MySpace ($\beta = 0{,}0598$ e $\nu = 0{,}0268$), a queda até 25% do pico dura 1,9 vez a subida.

## 3. O teorema vale também para quem acabou de entrar

O acesso à página pode vir de quem está na moda ($e$) ou só de quem acabou de entrar ($a e$). Para $y = a e = \exp(-u)\, e(u)$ temos $dy/dt = \beta\, y\, (e'(u) - e(u))$, e o mesmo raciocínio, com $u_1$ e $u_2$ agora definidos por $y(u_1) = y(u_2)$, leva a

$$
S' = \frac{\exp(pm)}{p R_0 \sinh x}\Big[(p+1)\sinh\big((p-1)x\big) - (p-1)\sinh\big((p+1)x\big)\Big],
\qquad x = \frac{u_2 - u_1}{2},\; m = \frac{u_1 + u_2}{2}
$$

Dividindo o colchete por $(p-1)(p+1)x$ sobra

$$
\frac{\sinh((p-1)x)}{(p-1)x} - \frac{\sinh((p+1)x)}{(p+1)x} < 0
$$

porque $\sinh(z)/z$ cresce com $|z|$ e $|p-1| < p+1$. Logo $S'$ tem o sinal de $1 - p$, como antes. $\blacksquare$

A diferença está no tamanho do efeito. Sem imitação e medindo a 25% do pico, a razão entre queda e subida de $ae$ não passa de 1,20 em todos os $R_0$ testados (resultado numérico, não demonstrado), enquanto a de $e$ cresce com $R_0$.

O teorema cobre $e$ e $ae$ separadamente. Para uma mistura dos dois, os picos não coincidem, e perto de $\nu = \beta$ o sinal pode mudar.

## 4. Empate: solução exata

Se $\nu = \beta$, o produto $a\,(d + 1/R_0)$ não muda no tempo. Com $g = 1/R_0$ e $x = \exp[(\beta-\gamma)(t - t_0)]$:

$$
a = \frac{1 + g x}{1 + x}, \qquad e = \frac{(1-g)^2\, x}{(1+x)(1+gx)}, \qquad a e = \frac{(1-g)^2\, x}{(1+x)^2}
$$

Trocar $x$ por $1/(gx)$ não altera $e$, e trocar $x$ por $1/x$ não altera $ae$: as duas curvas são simétricas no tempo. Esse caso serve de gabarito para o Runge-Kutta.

## 5. Se a pessoa também larga ao encontrar outro empolgado

Nos modelos de boato, quem espalha para ao encontrar qualquer um que já conheça a história, e não só quem já parou. O termo de imitação vira $\nu e (e + d)$. Como $e + d = 1 - a$, a mesma conta dá

$$
e(u) = (1 + p)\big[1 - \exp(-u)\big] - \Big(\frac{1}{R_0} + p\Big) u
$$

que é, a menos do fator $1 + p$, um SIR com $R_0' = (1+p)/(1/R_0 + p)$, menor que $R_0$. Nesse caso a queda é sempre mais lenta que a subida, seja qual for $\nu$. O teorema da seção 2, portanto, distingue apenas a imitação de quem já largou.

## 6. O que o teorema supõe

Parâmetros constantes durante a moda, população misturada (qualquer um pode influenciar qualquer um) e acessos proporcionais a $e$ ou a $ae$. Notícias, lançamentos com data marcada e fãs que demoram mais a cansar ficam fora do modelo. Um empurrão externo na subida, por exemplo, pode deixar a queda mais lenta mesmo com $\nu > \beta$. Por isso, nos dados reais, a assimetria é um indício dentro do modelo, não uma prova.
