# Problem Set 4 (adaptado): Dinâmica Populacional do Lúcio (*Esox lucius*) na Albufeira do Azibo

**Computação Básica · Proposta de problema para aprovação**

**Grupo:** Francisco Veiga (al82066) · Marco Maceda (al66694)

Baseado no *Problem Set 4: Simulating the Spread of Disease and Bacteria Population* (6.0002). Mantemos a estrutura do original (classes, herança, simulação estocástica, intervalos de confiança, relatório) e substituímos o problema por um caso real, com dados reais e biologia defensável.

**Entrega prevista no enunciado:** código e `ps4_azibo_writeup.pdf` (relatório). O código implementado neste repositório foi entretanto organizado em módulos; este documento mantém a especificação académica e o apêndice de esqueleto como referência, não como descrição da estrutura atual dos ficheiros.

---

## 1. A pergunta que queremos responder

> Na Albufeira do Azibo, o lúcio foi introduzido nos anos 90 e é hoje um predador estabelecido. **Um plano de captura seletiva consegue reduzir a população? E o que acontece se alguns lúcios forem mais difíceis de capturar do que outros e transmitirem essa característica aos descendentes?**

Não existe uma fórmula fechada que responda a isto: a população depende de acasos (quem morre, quem se reproduz, que tipo de ano hidrológico calha). Por isso vamos **simular muitas vezes** e medir:

1. a população média ao longo do tempo, com intervalo de confiança a 95 %;
2. a fração de peixes "tímidos" (difíceis de capturar) antes e depois do controlo;
3. a **probabilidade de extinção local** de cada cenário, também com intervalo de confiança.

---

## 2. Contexto real

| Facto | Valor | Fonte |
|---|---|---|
| Área inundada ao NPA | 410 ha | [R1] |
| Capacidade total / útil | 54,47 hm³ / 46,67 hm³ | [R1] |
| Nível de pleno armazenamento / mínimo de exploração | 602 m / 575 m | [R1] |
| Finalidades da barragem | Rega, abastecimento e valorização paisagística | [R1] |
| Estatuto | Paisagem Protegida, gerida pela Câmara Municipal de Macedo de Cavaleiros | [R2] |
| Introdução de espécies exóticas no estado selvagem | Interdita na Paisagem Protegida (art. 11.º, al. d)) | [R2] |
| Lúcio no Azibo | Introduzido nos anos 90; associado a uma redução marcada dos ciprinídeos | [R3] |
| Oscilação do nível da água observada (2000–2002 e 2007–2011) | Nunca excedeu 3 m | [R3] |
| Reprodução do lúcio | Na primavera, em zonas rasas e inundadas junto à margem | [R10] |
| Sensibilidade à água na desova | Descidas de nível expõem ovos e juvenis; níveis de primavera associados à força das classes anuais | [R11], [R12] |
| Regulação por densidade | Canibalismo e mortalidade de juvenis dependente da densidade | [R6] |
| Longevidade | Raramente passam os 12–13 anos na natureza | [R4] (cita Raat, 1988) |

**Escala.** `max_pop = 1000` é uma **unidade de escala**, não um censo de lúcios no Azibo. Não existe (que tenhamos encontrado) uma série pública de abundância de lúcio no Azibo; por isso reportamos tudo **em relação ao estado antes do controlo** (por exemplo, N(59)/N(29)), o que torna as conclusões pouco sensíveis a esta escolha.

---

## 3. Ficheiros e dados

| Ficheiro | Conteúdo |
|---|---|
| `sim/` | Implementação modular do modelo, estatística, simulação e ambiente |
| `tests/` | Testes unitários existentes para os módulos reutilizáveis |
| `plots/plot_helpers.py` | Funções auxiliares de gráficos |
| `data/azibo_volume_data.csv` | Série de origem do volume armazenado |
| `data/azibo_volume_data_clean.csv` | Série preparada usada pela aplicação |
| [`azibo_referencias_e_parametros.md`](azibo_referencias_e_parametros.md) | Fontes e verificação dos parâmetros |

### Dados reais: `azibo_volume_data_clean.csv`

O ficheiro preparado contém o volume armazenado em março e maio em percentagem da capacidade total (54 470 dam³). A implementação atual aceita os cabeçalhos `ano,mes,volume_pct` ou `year,month,vol_pct`.

Como o construímos:

1. A série de origem descarregada do portal SNIRH ([R13]) está em `data/azibo_volume_data.csv`.
2. `scripts/prepare_azibo_data.py` seleciona os registos de março e maio e calcula `volume_pct = 100 * volume_dam3 / 54470`.
3. A aplicação lê `data/azibo_volume_data_clean.csv`; anos sem observações de ambos os meses não entram no índice primaveril.

Este ficheiro alimenta o **forçamento ambiental** do modelo (Problema 4). Os anos sem os dois meses ficam de fora.

---

## 4. O modelo: convenções gerais

Todas as regras abaixo valem para **todos** os problemas. É aqui que fica definido o que os docstrings do esqueleto apenas resumem.

### 4.1 Tempo

Um passo de tempo é **um ano**. Assumimos que a captura (se houver) e a reprodução ocorrem no início da primavera, quando os lúcios se deslocam para zonas rasas para desovar [R10] e ficam mais acessíveis.

Uma simulação com `num_steps = 60` devolve **60 entradas** por ensaio: a entrada `0` é a população inicial e a entrada `j` é a população após `j` atualizações (59 atualizações no total). O último instante é `t = 59`.

### 4.2 O que acontece num ano (`update`)

Por esta ordem exata:

1. **Mortalidade natural.** Para cada peixe, por ordem da lista, chama-se `is_killed()`. Os que sobrevivem formam a lista de sobreviventes.
2. **Captura** (só em `ManagedReservoir` com o plano ativo). Para cada sobrevivente, por ordem, sorteia-se se é capturado. Os capturados são removidos definitivamente.
3. **Densidade.** `pop_density = len(sobreviventes) / max_pop`, calculada **depois** da mortalidade e da captura e **antes** da reprodução. Todos os sobreviventes contam, incluindo os imaturos.
4. **Envelhecimento e reprodução.** Para cada sobrevivente, por ordem: `grow_older()` e depois `reproduce(pop_density, env_factor)`. Quem lança `NoChildException` não deixa descendente.
5. **Nova população** = sobreviventes + recrutas. Os recrutas nascem com `age = 0` e **não** envelhecem neste passo.

### 4.3 Recrutamento

Um peixe maduro (`age >= maturity_age`) tem, em cada ano, uma probabilidade de produzir **um recruta**:

```
p_recruta = birth_prob × (1 − pop_density) × env_factor      (limitado a [0, 1])
```

- `(1 − pop_density)` representa a regulação por densidade (canibalismo, competição por abrigo e presas) [R6].
- `env_factor` representa o efeito do ano hidrológico (Problema 4). Em ambiente constante vale `1.0`.
- `birth_prob` **não é fecundidade**. Uma fêmea madura põe milhares de ovos (da ordem de 20 000 num lago estudado [R7]), mas quase todos morrem. `birth_prob` é o número esperado de **recrutas efetivos** (sobreviventes ao primeiro ano) por peixe maduro, e é o parâmetro que calibramos.

### 4.4 Ordem dos sorteios (reprodutibilidade)

Usamos apenas `random.random()` (e `random.choice` para o ambiente). Para que `random.seed(...)` dê os mesmos resultados a todos, cada método faz **os sorteios nesta ordem**:

| Método | Sorteios |
|---|---|
| `SimplePike.is_killed` | Se `age >= max_age`, devolve `True` **sem sortear**. Caso contrário, 1 sorteio: `random.random() < death_prob`. |
| `SimplePike.reproduce` | Se `age < maturity_age`, lança `NoChildException` **sem sortear**. Caso contrário, 1 sorteio: `random.random() < p_recruta`. |
| `BehavioralPike.reproduce` | Imaturo: sem sorteio. Sorteio 1: sucesso do recrutamento. Se houve sucesso, sorteio 2: `random.random() < inherit_prob` (herda o tipo da mãe/pai). Se **não** herdou, sorteio 3: `random.random() < p_shy_base` (o filho é tímido). |
| `ManagedReservoir.update` (captura) | 1 sorteio por sobrevivente: capturado se `random.random() < q`. |

### 4.5 Parâmetros

| Parâmetro | Valor | Estatuto | Justificação |
|---|---|---|---|
| `max_pop` | 1000 | Escala | Unidade de escala (Secção 2) |
| `initial_pop` | 100 | Escala | 10 % de `max_pop`; peixes com `age = 2` |
| `death_prob` | 0,25 | Pressuposto | Mortalidade natural anual. Lago não explorado tem "baixa mortalidade" [R7]; lago explorado excede 50 % [R9]. Testamos 0,20 a 0,35 |
| `max_age` | 12 | Literatura | [R4] |
| `maturity_age` | 2 | Pressuposto | Intervalo 2–3 anos; testamos 3 |
| `birth_prob` | 0,75 | **Calibrado** | Problema 4 |
| `gamma` | 0,25 | Pressuposto | Um desvio-padrão do índice hidrológico altera o recrutamento em ±25 %; testamos 0 a 0,35 |
| `p_shy_base` | 0,15 | Pressuposto | Fração de tímidos na população não perturbada |
| `inherit_prob` | 0,5 | Pressuposto | O comportamento tem componente hereditária [R4]; 0,5 é um ponto médio assumido. Testamos 0,3 a 0,7 |
| `shy_cost` | 0,15 | Pressuposto | Custo reprodutivo do perfil tímido. Em [R4] não se detetou seleção natural sobre a atividade, logo o custo é pequeno; testamos 0 a 0,30 |
| `capture_prob_active` | 0,15 | Literatura | Exploração recreativa de lúcio: F = 0,04–0,22 [R4], ou seja, 4 %–20 % ao ano (`u = 1 − e^(−F)`); redes removem < 15 % por ano [R9] |
| `capture_prob_shy` | 0,03 | Pressuposto | Vulnerabilidade relativa de 0,2 face aos ativos; sentido apoiado por [R4], [R5] |

---

## 5. Problemas

### Problema 1: Modelo base sem controlo

Implementamos `SimplePike` e `Reservoir` segundo as Secções 4.2 a 4.4.

**`SimplePike`**
- `__init__(birth_prob, death_prob, age=0, maturity_age=2, max_age=12)`
- `get_age()`, `grow_older()` (soma 1 à idade)
- `is_killed()`: mortalidade natural anual e senescência.
- `reproduce(pop_density, env_factor=1.0)`: devolve um novo `SimplePike` com `age = 0`, ou lança `NoChildException`.

**`Reservoir`**
- `__init__(pikes, max_pop)`
- `get_total_pop()`
- `update(env_factor=1.0)`: aplica a Secção 4.2 e devolve a população total.

Durante a depuração usamos `random.seed(0)` e **removemo-lo antes de entregar**.

### Problema 2: Dinâmica natural (sem controlo, ambiente constante)

Implementamos `simulation_without_control` (60 passos, 50 ensaios) e usamos `make_one_curve_plot` para desenhar a população média.

A função devolve uma lista 2D `populations[i][j]` (ensaio `i`, instante `j`).

**O que esperamos ver.** A população cresce a partir de 100, estabiliza perto de metade de `max_pop` (≈ 500) e demora cerca de **20 anos** a atingir 80 % do patamar. Isto é coerente com um predador introduzido nos anos 90 que já tinha impacto detetável nas monitorizações de 2000–2011 [R3].

Incluímos o gráfico no relatório.

### Problema 3: Intervalos de confiança

Implementamos, **sem** `numpy.std`:

- `calc_pop_avg(populations, t)`: média entre ensaios no instante `t`.
- `calc_pop_std(populations, t)`: desvio-padrão **populacional** (divide por `n`).
- `calc_95_ci(populations, t)`: devolve `(média, 1.96 × SEM)` com `SEM = σ / √n`.
- `calc_prop_ci(successes, n)`: devolve `(p, inferior, superior)`, o IC de **Wilson** a 95 % para **proporções** (por exemplo, a probabilidade de extinção). Com `z = 1,96`: centro `= (p + z²/2n) / (1 + z²/n)` e meia-largura `= z / (1 + z²/n) × √(p(1−p)/n + z²/4n²)`.

Registamos no relatório o IC a 95 % da população **sem controlo** em `t = 29` e `t = 59`.

> **Porque Wilson e não Wald (Problema 7).** O IC de Wald, `p ± 1,96 × √(p(1−p)/n)`, é fraco quando `p` está perto de 0 ou de 1 e `n` é pequeno: com `p = 0` devolve largura 0, o que **não** significa certeza. O IC de Wilson não é simétrico em torno de `p` e mantém largura positiva nesses casos (por exemplo, 0 extinções em 20 ensaios dá `[0; 0,161]`).

### Problema 4: Dados reais e calibração

É aqui que os dados reais entram no modelo.

**4.1 Forçamento ambiental (dados reais).**
- `load_spring_index(filename)`: lê o CSV preparado (`data/azibo_volume_data_clean.csv`) e devolve um dicionário `{ano: volume_pct(maio) − volume_pct(março)}`, em pontos percentuais. Só inclui anos com os dois meses. Uma descida na primavera é desfavorável ao recrutamento [R11]; uma subida é favorável [R12].
- `standardize(values)`: devolve os *z-scores* (média 0, desvio-padrão populacional 1).
- `tercile_pools(z)`: devolve `(desfavoraveis, favoraveis)`, isto é, os `len(z)//3` valores mais baixos e os `len(z)//3` mais altos.
- `env_factor(z, gamma=0.25, lo=0.5, hi=1.5)`: devolve `min(hi, max(lo, 1 + gamma × z))`.

**Porque padronizamos.** No Azibo o nível da água raramente varia mais de 3 m [R3], logo o sinal bruto é pequeno. Não existe uma relação dose-resposta publicada para esta albufeira, por isso **assumimos** `gamma = 0,25` e testamos a sensibilidade no Problema 7.

**4.2 Calibração de `birth_prob`.**
- `fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60)`: para cada candidato corre `simulation_without_control`, calcula a média, entre ensaios, da média das **últimas 10 entradas** e devolve `(melhor_b, tabela)`, em que `tabela` é uma lista de `(b, média, erro_absoluto)`.

**Como justificamos o alvo.** Não encontrámos série pública de abundância do lúcio no Azibo para ajustar por RMSE. Calibramos por **estacionaridade**: procuramos o `birth_prob` que faz a população sem controlo estabilizar em ≈ 0,5 `max_pop`, dadas as taxas vitais da literatura. Validamos depois com um facto documentado (impacto em ~10–20 anos, Problema 2). Como reportamos razões em relação ao estado pré-controlo, a escolha do alvo pesa pouco nas conclusões.

> **Extensão opcional.** Se obtivermos uma série real de capturas por unidade de esforço (Câmara Municipal, ICNF, IPB), substituímos o critério por um ajuste de `birth_prob` e `gamma` por RMSE.

### Problema 5: Perfis comportamentais e plano de controlo parcial

Aqui substituímos a "resistência a antibióticos" do PS4 por algo biologicamente defensável.

**A ideia.** Os lúcios diferem de forma consistente no comportamento (atividade, exploração, risco). Os mais **ativos** encontram artes de pesca passivas (redes, anzóis) com mais frequência e são capturados mais vezes. Os mais **tímidos** usam mais os refúgios (zonas profundas ou estruturadas) e escapam mais. Medido num lago real, o comportamento afetou a probabilidade de captura **independentemente do tamanho** [R4]. A seleção pela pesca de peixes tímidos (*timidity syndrome*) é uma hipótese sustentada por vários estudos [R4], [R5], e a seleção induzida pela pesca recreativa no lúcio também foi estudada ao nível da reprodução [R8]. Há, porém, debate sobre a evolução observada na natureza [R4].

**Mapeamento face ao PS4**

| PS4 (bactérias) | Esta proposta (lúcios) | Porque mudámos |
|---|---|---|
| Resistente a antibiótico | Perfil **tímido** | Comportamento difícil de capturar, não "imunidade" |
| Antibiótico mata 100 % dos não resistentes | Captura com probabilidade `q < 1` por tipo | Nenhuma captura é completa; < 15 % ao ano nos casos documentados [R9] |
| Não resistentes morrem com `death_prob / 4` | Tímidos têm **custo reprodutivo** `shy_cost` | Compromisso realista entre risco e crescimento/reprodução |
| Mutação dependente da densidade | Herança com probabilidade `inherit_prob`, **independente da densidade** | A dependência da densidade não tinha base biológica |

**`BehavioralPike(SimplePike)`**
- `__init__(birth_prob, death_prob, shy, inherit_prob, p_shy_base, shy_cost, age=0, maturity_age=2, max_age=12)`
- `get_shy()`
- `reproduce(pop_density, env_factor=1.0)`: `p_recruta` como na Secção 4.3, **multiplicada por `(1 − shy_cost)` se o peixe for tímido**. O filho herda o tipo com probabilidade `inherit_prob`; caso contrário é tímido com probabilidade `p_shy_base` (ordem dos sorteios na Secção 4.4).
- `is_killed()` é herdado: a mortalidade natural é igual nos dois tipos.

**`ManagedReservoir(Reservoir)`**
- `__init__(pikes, max_pop, capture_prob_active, capture_prob_shy)`
- `activate_control_plan()`: liga o plano.
- `get_shy_pop()`: número de tímidos.
- `update(env_factor=1.0)`: Secção 4.2, com o passo de captura **só se o plano estiver ativo**. Um ativo é capturado com probabilidade `capture_prob_active`; um tímido com `capture_prob_shy`.

### Problema 6: Cenários A e B com anos hidrológicos reais

Implementamos `simulation_with_control` e corremos dois cenários. Em vez de inventar taxas de natalidade, **os cenários vêm dos dados reais** do Problema 4.

- **Cenário A (anos favoráveis):** em cada passo o `z` é sorteado do tercil **superior** da série de índices.
- **Cenário B (anos desfavoráveis):** o `z` é sorteado do tercil **inferior**.

**`simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30, ...)`** devolve `(populations, shy_populations)`, duas listas 2D. Em cada ensaio:

1. Cria `initial_pop` `BehavioralPike` com `age = 2`, cada um tímido com probabilidade `p_shy_base` (1 sorteio por peixe).
2. Regista a entrada 0.
3. Para `u = 1 … num_steps − 1`: se `u == control_step`, liga o plano; sorteia `z = random.choice(env_pool)`; chama `update(env_factor(z, gamma))`; regista total e tímidos.

Portanto, **29 atualizações sem controlo e 30 com controlo**. O primeiro efeito do plano vê-se na entrada 30.

Para cada cenário (50 ensaios):
- desenhamos um gráfico com `make_two_curve_plot` (população total e população tímida);
- calculamos **4 intervalos de confiança a 95 %** em `t = 59` (total e tímidos, para A e B);
- estimamos a **probabilidade de extinção** (`N(59) = 0`) com `calc_prop_ci`;
- calculamos a razão `N(59) / N(29)` e a quota de tímidos em `t = 29` e `t = 59`.

**O que esperamos ver.** Antes do controlo, A estabiliza num patamar bem mais alto que B. Após o controlo, a população desce nos dois cenários. Em A a descida é gradual e a população sobrevive; em B pode aproximar-se da extinção. A quota de tímidos aumenta nos dois (valores de referência na Secção 6.3).

### Problema 7: Relatório e discussão

No `ps4_azibo_writeup.pdf` incluímos os **3 gráficos** (Problema 2 e os dois do Problema 6), os IC e respondemos às questões abaixo.

**Comparação entre os cenários A e B**
1. O que acontece à população total **antes** do controlo?
2. O que acontece à subpopulação tímida **antes** do controlo?
3. O que acontece à população total **logo após** e **a longo prazo** depois do controlo?
4. O que acontece à subpopulação tímida depois do controlo e que implicações isso tem para a gestão real do Azibo?

**Análise adicional**
5. **Extinção.** Qual a probabilidade de extinção em A e em B, com IC? Porque é que o IC de Wald engana quando `p = 0`, e o que muda com o IC de Wilson que usamos? Que outras melhorias seriam possíveis (por exemplo, mais ensaios)?
6. **Sensibilidade.** No cenário com todos os anos (`env_pool` completo), variamos **um parâmetro de cada vez** e registamos `N(59)/N(29)`: `shy_cost ∈ {0, 0.15, 0.30}`, `capture_prob_shy ∈ {0.03, 0.08}`, `gamma ∈ {0, 0.25}`, `death_prob ∈ {0.20, 0.25, 0.30}`. Qual o parâmetro que mais pesa? O que acontece com `gamma = 0`?
7. **Plano alternativo.** Acrescentamos o argumento `drawdown_factor` (por omissão `1.0`) que multiplica o `env_factor` **a partir de `control_step`**, para modelar uma descida controlada do nível na época de desova, que expõe ovos e juvenis [R11]. Comparamos "só captura", "só descida" (`0.6`) e "ambos" em A, B e no cenário completo. Esta medida é hipotética e exige compatibilização com a rega e o abastecimento [R1] e com a gestão da Paisagem Protegida [R2].
8. **Limitações.** O que o modelo ignora? (sexos, tamanho e crescimento, presas e ciprinídeos, migração, tipo de comportamento binário, `gamma` e `shy_cost` assumidos, ausência de série de abundância para validar.)

---

## 6. Testes (especificação de referência)

Os testes descritos nesta secção são a especificação originalmente proposta. A implementação atual tem testes em `tests/`; a secção estatística abaixo documenta valores de referência antigos baseados numa série sintética e não resultados recalculados com os dados atuais.

### 6.1 Série de teste (sintética)

Os testes usam uma série **sintética** de 30 *z-scores*, só para testes. **Não representa o Azibo.**

```python
import random, math

def make_test_pool(seed=12345, n=30):
    r = random.Random(seed)
    zs = [r.gauss(0, 1) for _ in range(n)]
    m = sum(zs) / n
    sd = math.sqrt(sum((z - m) ** 2 for z in zs) / n)
    return [(z - m) / sd for z in zs]
```

### 6.2 Testes unitários (deterministas, sem tolerâncias)

| ID | Verifica | Esperado |
|---|---|---|
| U1 | `calc_pop_avg([[10,1],[14,3]], 0)` | `12.0` |
| U2 | `calc_pop_std` na mesma entrada | `2.0` |
| U3 | `calc_95_ci` na mesma entrada | `(12.0, 2.7719…)` |
| U4 | `calc_prop_ci(30, 100)` / `calc_prop_ci(0, 20)` | `(0.3, 0.2189…, 0.3959…)` / `(0.0, 0.0, 0.1611…)` |
| U5 | `SimplePike(1.0, 0.0, age=2).reproduce(0.0)` | devolve `SimplePike` com `age == 0` |
| U6 | Peixe com `age = 1` (`maturity_age = 2`) | lança `NoChildException` |
| U7 | `reproduce(1.0)` (densidade 1) | lança `NoChildException` |
| U8 | `is_killed` com `death_prob` 1 / 0 | `True` / `False` |
| U9 | `is_killed` com `age = 12` e `death_prob = 0` | `True` |
| U10 | `is_killed` com `age = 11` e `death_prob = 0` | `False` |
| U11 | `Reservoir` com 5 peixes `age=1`, `birth_prob=1`, `death_prob=0`, `max_pop=10**9` | `update() == 10` |
| U12 | Igual, mas com `age=0` | `update() == 5` (envelhecem, ainda imaturos) |
| U13 | Igual a U11, mas com `death_prob=1` | `update() == 0` |
| U14 | 5 peixes `age=3`, `birth_prob=1`, `max_pop=5` | `update() == 5` (densidade 1, sem recrutas) |
| U15 | `BehavioralPike`, `inherit_prob=1`, ativo / tímido | filho ativo / tímido |
| U16 | `inherit_prob=0`, `p_shy_base` = 0 / 1 | filho ativo / tímido |
| U17 | Tímido com `shy_cost=1` | lança `NoChildException`; um ativo com `shy_cost=1` reproduz-se |
| U18 | `ManagedReservoir` (10 ativos + 10 tímidos, `birth_prob=0`, `death_prob=0`), plano **desligado**, `q_active=1`, `q_shy=0` | `update() == 20` |
| U19 | Igual a U18 com plano **ligado** | `update() == 10` e `get_shy_pop() == 10` |
| U20 | `env_factor(0)`, `(1)`, `(-1)`, `(-3)`, `(3)` | `1.0`, `1.25`, `0.75`, `0.5`, `1.5` |
| U21 | `standardize` | média 0 e desvio-padrão populacional 1 |
| U22 | `tercile_pools([1.0 … 9.0])` | `([1,2,3], [7,8,9])` |

### 6.3 Testes estatísticos (semente fixa, com tolerâncias)

Cada teste faz `random.seed(0)` e 50 ensaios. As bandas vêm de uma solução de referência corrida com **10 sementes** e alargadas, porque duas implementações corretas diferem apenas em ruído. O cenário A usa `tercile_pools(make_test_pool())[1]` e o B usa `[0]`.

| ID | Situação | Grandeza | Banda aceite | Referência (seed 0) |
|---|---|---|---|---|
| S1 | Sem controlo, `birth_prob=0.75`, ambiente constante | média em `t=29` | 455 – 495 | 472 ± 10 |
| S2 | Idem | média em `t=59` | 495 – 530 | 512 ± 7 |
| S3 | Calibração: `fit_birth_prob([0.60, …, 0.95], 500, 30)` | `melhor_b` | 0.70, 0.75 ou 0.80 | 0.75 |
| S4 | Cenário A | média em `t=29` | 625 – 685 | 649 ± 13 |
| S5 | Cenário A | total em `t=59` | 200 – 250 | 220 ± 12 |
| S6 | Cenário A | tímidos em `t=59` | 50 – 72 | 58 ± 5 |
| S7 | Cenário A | P(extinção) | ≤ 0.04 | 0.00 |
| S8 | Cenário B | média em `t=29` | 175 – 215 | 193 ± 11 |
| S9 | Cenário B | total em `t=59` | 6 – 17 | 10,6 ± 2,3 |
| S10 | Cenário B | P(extinção) | 0.02 – 0.22 | 0.10 ± 0.08 |
| S11 | A vs B | `N(59)/N(29)` | A > B | 0,34 vs 0,055 |
| S12 | A e B | quota de tímidos | maior em `t=59` do que em `t=29` | A: 0,14 → 0,26; B: 0,14 → 0,32 |

Valores de calibração (seed 0, 30 ensaios, média das últimas 10 entradas): `b = 0.60 → 286`, `0.65 → 367`, `0.70 → 453`, **`0.75 → 508`**, `0.80 → 558`, `0.85 → 604`, `0.90 → 651`, `0.95 → 683`.

> **Aviso.** Estes valores usam a série sintética. Com a série real do SNIRH os números mudam em pormenor (os terços de anos favoráveis e desfavoráveis serão outros), mas a ordem de grandeza e as relações (S11, S12) devem manter-se.

**Valores indicativos para o plano alternativo (Problema 7, questão 7).** Série sintética, 40 ensaios, razão `N(59)/N(29)`:

| Cenário | Só captura | Só descida (`0.6`) | Ambos |
|---|---|---|---|
| A | 0,34 | 0,37 | 0,03 |
| B | 0,05 | 0,11 | ≈ 0 (extinção em 34/40) |
| Todos os anos | 0,15 | 0,22 | 0,01 |

---

## 7. Entrega e avaliação

**Carga estimada:** 10–14 horas por grupo (sugestão a ajustar pelo docente).

**Critérios de avaliação propostos (100 pontos):**

| Parte | Pontos |
|---|---|
| Problema 1: classes base | 15 |
| Problema 2: simulação sem controlo e gráfico | 10 |
| Problema 3: estatística (incluindo proporção) | 10 |
| Problema 4: dados reais e calibração | 15 |
| Problema 5: perfis comportamentais e plano de controlo | 15 |
| Problema 6: cenários A e B, IC e extinção | 15 |
| Problema 7: relatório e discussão | 20 |

**Antes de entregar:**
1. Remover `random.seed(...)` do código.
2. No início de cada ficheiro, em comentário: nome, colaboradores e horas gastas.
3. Correr o código e os testes sem erros.
4. O relatório é um **PDF** (não `.doc` nem `.docx`) com os 3 gráficos, os IC, a probabilidade de extinção e as respostas às questões 1–8.

---

## 8. Referências

- **[R1]** APA/INAG, *Ficha da Barragem do Azibo*: <https://cnpgb.apambiente.pt/gr_barragens/gbingles/FichasIng/AzibofichaIng.htm>
- **[R2]** Decreto Regulamentar n.º 13/99, de 3 de agosto (Paisagem Protegida da Albufeira do Azibo): <https://faolex.fao.org/docs/pdf/por23177.pdf>
- **[R3]** Geraldes, A. M.; Afonso, S. (2014). *Environmental forcing of crustacean zooplankton in a Mediterranean reservoir (River Douro watershed)*. XVII Congresso da Associação Ibérica de Limnologia: <https://bibliotecadigital.ipb.pt/entities/publication/5f55b082-0672-483a-bc15-2109a2c9578c>
- **[R4]** Monk, C. T. et al. (2021). *The battle between harvest and natural selection creates small and shy fish*. PNAS 118(9): <https://doi.org/10.1073/pnas.2009451118>
- **[R5]** Klefoth, T. et al. (2017). *Toward a mechanistic understanding of vulnerability to hook-and-line fishing: boldness as the basic target of angling-induced selection*. Evolutionary Applications 10: <https://doi.org/10.1111/eva.12504>
- **[R6]** Hühn, D. et al. (2014). *Natural recruitment, density-dependent juvenile survival, and the potential for additive effects of stock enhancement: an experimental evaluation of stocking northern pike fry*: <https://www.agrar.hu-berlin.de/de/institut/departments/dntw/jp_bfm/publ_html/Huehn_et_al-_2014>
- **[R7]** Mosindy, T., *The ecology of northern pike, Esox lucius, in Savanne Lake, Ontario*: <https://core.ac.uk/download/84406165.pdf>
- **[R8]** Arlinghaus, R.; Matsumura, S.; Dieckmann, U. (2009). *Quantifying selection differentials caused by recreational fishing: application to reproductive investment in pike*. Evolutionary Applications 2: <https://www.agrar.hu-berlin.de/de/institut/departments/dntw/jp_bfm/publ_html/EvoAppl20092>
- **[R9]** Minnesota DNR, Fisheries Research Unit (Brainerd), relatório sobre remoção de lúcios pequenos por redes: <https://www.lrl.mn.gov/docs/pre2003/other/920486.pdf>
- **[R10]** FishBase, *Esox lucius*: <https://fishbase.se/summary/258>
- **[R11]** Wilcox, D. E. (1979). *The effect of various water level regimes on fish production in the Leech Lake Reservoir*: <https://www.lrl.mn.gov/docs/pre2003/other/800399.pdf>
- **[R12]** Smith, B. M. et al. (2007). *Year-class formation of upper St. Lawrence River northern pike*. NAJFM 27: <https://pubs.usgs.gov/publication/70029975>
- **[R13]** SNIRH: <https://snirh.apambiente.pt>. Boletim semanal de albufeiras (inclui o Azibo, 54 470 dam³): <https://apambiente.pt/sites/default/files/_SNIAMB_Agua/DRH/MonitorizacaoAvaliacao/BoletimAlbufeiras/Semanal.pdf>

**Verificação detalhada dos parâmetros:** [`azibo_referencias_e_parametros.md`](azibo_referencias_e_parametros.md)

---

## Apêndice A: esqueleto `ps4_azibo.py`

```python
# Problem Set 4 (adaptado): Dinâmica populacional do lúcio na Albufeira do Azibo
# Nome: Francisco Veiga (al82066), Marco Maceda (al66694)
# Colaboradores (Discussão):
# Tempo:

import csv
import math
import random

from plot_helpers import make_one_curve_plot, make_two_curve_plot


class NoChildException(Exception):
    """O peixe não deixou descendente neste ano."""


# ---------------------------------------------------------------- Problema 1
class SimplePike(object):
    def __init__(self, birth_prob, death_prob, age=0, maturity_age=2, max_age=12):
        # TODO
        pass

    def get_age(self):
        # TODO
        pass

    def grow_older(self):
        """Soma 1 à idade."""
        # TODO
        pass

    def is_killed(self):
        """Se age >= max_age: True, sem sortear.
        Caso contrário: 1 sorteio, random.random() < death_prob."""
        # TODO
        pass

    def reproduce(self, pop_density, env_factor=1.0):
        """Imaturo (age < maturity_age): NoChildException, sem sortear.
        Maduro: p = birth_prob * (1 - pop_density) * env_factor, limitado a [0, 1];
        1 sorteio, random.random() < p. Devolve SimplePike(age=0) ou lança NoChildException."""
        # TODO
        pass


class Reservoir(object):
    def __init__(self, pikes, max_pop):
        # TODO
        pass

    def get_total_pop(self):
        # TODO
        pass

    def update(self, env_factor=1.0):
        """Secção 4.2: (1) mortalidade, (2) densidade, (3) grow_older + reproduce,
        (4) nova lista = sobreviventes + recrutas. Devolve a população total."""
        # TODO
        pass


# ---------------------------------------------------------------- Problema 2
def simulation_without_control(num_trials=50, num_steps=60, birth_prob=0.75,
                               death_prob=0.25, max_pop=1000, initial_pop=100):
    """Ambiente constante (env_factor = 1.0). initial_pop SimplePike com age=2.
    Devolve populations[i][j], com num_steps entradas por ensaio (entrada 0 = inicial).
    Termina com make_one_curve_plot."""
    # TODO
    pass


# ---------------------------------------------------------------- Problema 3
def calc_pop_avg(populations, t):
    # TODO
    pass


def calc_pop_std(populations, t):
    """Desvio-padrão populacional (divide por n), sem numpy.std."""
    # TODO
    pass


def calc_95_ci(populations, t):
    """Devolve (média, 1.96 * SEM)."""
    # TODO
    pass


def calc_prop_ci(successes, n):
    """IC de Wilson a 95 %. Devolve (p, inferior, superior)."""
    # TODO
    pass


# ---------------------------------------------------------------- Problema 4
def load_spring_index(filename):
    """Lê ano,mes,volume_pct. Devolve {ano: volume_pct(mes=5) - volume_pct(mes=3)},
    só para anos com os dois meses."""
    # TODO
    pass


def standardize(values):
    """z-scores: média 0, desvio-padrão populacional 1."""
    # TODO
    pass


def tercile_pools(z):
    """Devolve (desfavoraveis, favoraveis): os len(z)//3 menores e os len(z)//3 maiores."""
    # TODO
    pass


def env_factor(z, gamma=0.25, lo=0.5, hi=1.5):
    """min(hi, max(lo, 1 + gamma * z))."""
    # TODO
    pass


def fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60):
    """Para cada b: simulation_without_control; média entre ensaios da média das
    últimas 10 entradas. Devolve (melhor_b, [(b, média, erro_absoluto), ...])."""
    # TODO
    pass


# ---------------------------------------------------------------- Problema 5
class BehavioralPike(SimplePike):
    def __init__(self, birth_prob, death_prob, shy, inherit_prob, p_shy_base,
                 shy_cost, age=0, maturity_age=2, max_age=12):
        # TODO
        pass

    def get_shy(self):
        # TODO
        pass

    def reproduce(self, pop_density, env_factor=1.0):
        """Como SimplePike.reproduce, com p multiplicado por (1 - shy_cost) se tímido.
        Sorteio 1: sucesso. Sorteio 2 (se sucesso): random.random() < inherit_prob
        => filho com o mesmo tipo. Senão, sorteio 3: random.random() < p_shy_base
        => filho tímido. Devolve BehavioralPike(age=0) ou lança NoChildException."""
        # TODO
        pass


class ManagedReservoir(Reservoir):
    def __init__(self, pikes, max_pop, capture_prob_active, capture_prob_shy):
        # TODO
        pass

    def activate_control_plan(self):
        # TODO
        pass

    def get_shy_pop(self):
        # TODO
        pass

    def update(self, env_factor=1.0):
        """Secção 4.2: (1) mortalidade, (2) captura se o plano estiver ativo
        (1 sorteio por sobrevivente), (3) densidade, (4) grow_older + reproduce,
        (5) sobreviventes + recrutas. Devolve a população total."""
        # TODO
        pass


# ---------------------------------------------------------------- Problema 6
def simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30,
                            birth_prob=0.75, death_prob=0.25, max_pop=1000,
                            initial_pop=100, inherit_prob=0.5, p_shy_base=0.15,
                            shy_cost=0.15, capture_prob_active=0.15,
                            capture_prob_shy=0.03, gamma=0.25, drawdown_factor=1.0):
    """Devolve (populations, shy_populations). Em cada ensaio: initial_pop BehavioralPike
    com age=2 (tímido com prob. p_shy_base); entrada 0; para u = 1..num_steps-1:
    se u == control_step liga o plano; z = random.choice(env_pool);
    update(env_factor(z, gamma)) [x drawdown_factor se u >= control_step, Problema 7];
    regista total e tímidos. Termina com make_two_curve_plot."""
    # TODO
    pass


# ---------------------------------------------------------------- Chamadas de referência
if __name__ == "__main__":
    # random.seed(0)  # só para depurar; remover antes de entregar

    # Problema 2
    populations = simulation_without_control()
    # Problema 3: calc_95_ci(populations, 29) e calc_95_ci(populations, 59)

    # Problema 4
    index = load_spring_index("data/azibo_volume_data_clean.csv")
    z = standardize(list(index.values()))
    unfavourable, favourable = tercile_pools(z)

    # Problema 6
    pop_A, shy_A = simulation_with_control(50, favourable)      # Cenário A
    pop_B, shy_B = simulation_with_control(50, unfavourable)    # Cenário B
```
