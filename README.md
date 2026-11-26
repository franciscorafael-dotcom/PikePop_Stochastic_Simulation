# Dinâmica Populacional do Lúcio (*Esox lucius*) na Albufeira do Azibo

Proposta de problem set para **Computação Básica**, adaptada do *Problem Set 4: Simulating the Spread of Disease and Bacteria Population*.

**Grupo:** Francisco Veiga (al82066) · Marco Maceda (al66694)

Simulamos, de forma estocástica, a população de lúcios na Albufeira do Azibo (Macedo de Cavaleiros) e avaliamos o efeito de um plano de captura seletiva quando alguns peixes são mais difíceis de capturar do que outros. O modelo usa dados reais (a série de volume armazenado da albufeira) e parâmetros retirados da literatura.

---

## Ficheiros

| Ficheiro | O que é | Estado |
|---|---|---|
| [`PROBLEM_SET_LUCIO_AZIBO.md`](PROBLEM_SET_LUCIO_AZIBO.md) | **Enunciado completo** (7 problemas, convenções do modelo, testes, avaliação, referências) | Pronto |
| [`azibo_referencias_e_parametros.md`](azibo_referencias_e_parametros.md) | **Fontes e verificação dos parâmetros** | Nosso, a rever |
| `ps4_azibo.py` | Esqueleto do código | O texto está no Apêndice A do enunciado; falta extrair para `.py` |
| `ps4_azibo_tests.py` | Testes unitários e estatísticos | Especificados na Secção 6; falta escrever |
| `plot_helpers.py` | `make_one_curve_plot`, `make_two_curve_plot` | Falta escrever |
| `data/azibo_volume_mensal.csv` | Série real do volume armazenado (SNIRH) | Falta descarregar (passos na Secção 3 do enunciado) |

## Fontes dos parâmetros

Para verificar de onde vem cada número do modelo, vê o ficheiro [`azibo_referencias_e_parametros.md`](azibo_referencias_e_parametros.md). A tabela de parâmetros do enunciado (Secção 4.5) indica, para cada valor, se é **oficial**, da **literatura**, uma **escala**, um **pressuposto** ou **calibrado**.

**Critério para manter uma entrada nesse ficheiro:** sustenta um valor da Secção 2 ou da tabela 4.5 do enunciado. O que não sustenta nenhum valor sai.

---

## Correções face à proposta anterior

| Problema identificado | Como o corrigimos |
|---|---|
| Os dados reais só serviam de contexto, sem entrar no modelo | A série de volume armazenado do SNIRH passa a ser o **forçamento ambiental**. Os cenários A e B são os terços de anos mais favoráveis e mais desfavoráveis da série real, e não taxas inventadas |
| Sem calibração nem validação | Problema 4: `fit_birth_prob` calibra por estacionaridade e valida contra um facto documentado (impacto em ~10–20 anos). Fica explícito que não há série pública de abundância |
| "Adaptação" biologicamente fraca | Substituída por **perfis comportamentais** (tímido/ativo), com evidência em lúcio [Monk et al. 2021] e custo reprodutivo para o tipo tímido |
| "Só os adaptados sobrevivem" era irrealista | Captura **parcial**: ativos 15 % ao ano, tímidos 3 % ao ano, dentro do intervalo da literatura (< 15 % por redes; 4–20 % em pesca recreativa) |
| Mutação dependente da densidade, sem base biológica | Removida. A herança do tipo tem probabilidade `inherit_prob`, independente da densidade |
| Risco de extinção no Cenário B não explicitado | Passa a haver **probabilidade de extinção** com IC e valores de referência (A ≈ 0, B ≈ 0,10) |
| Fórmula de reprodução e ordem de eventos ambíguas | Secções 4.2 a 4.4: ordem exata dos eventos, definição de `pop_density` e **ordem dos sorteios** |
| Testes vagos e não reprodutíveis | 22 testes unitários deterministas e 12 estatísticos com semente fixa e bandas de tolerância |
| Números físicos sem fonte | Todos ligados a fontes. Retirámos "área de concessão de pesca de 223,017 ha" (não conseguimos verificar) e "introduzida ilegalmente" (não confirmado para o Azibo) |
| Escala confusa ("1 indivíduo por 0,41 ha") | `max_pop = 1000` é uma **unidade de escala**; reportamos razões face ao estado pré-controlo |
| Resto de "capacidade do paciente" | Corrigido |
| Sem critérios de avaliação nem carga horária | Secção 7 do enunciado |
| Só um tipo de plano de controlo | Problema 7 compara captura, descida do nível na desova e ambos |
| Texto na 3.ª pessoa ("os alunos...") | Reescrito na 1.ª pessoa do plural |

## Estrutura do código e API

- `sim/models.py`: peixes e reservatórios.
- `sim/simulation.py`: simulações e calibração.
- `sim/stats.py`: médias, desvios-padrão e intervalos de confiança.
- `sim/environment.py`: leitura do CSV e transformação do índice hidrológico.
- `api/`: schemas e endpoints FastAPI.

Instala as dependências com `pip install -r requirements.txt` e inicia a API a
partir da raiz do projeto com `uvicorn api.main:app --reload`. A documentação
interativa fica disponível em `/docs`; a interface está na raiz (`/`) e os
endpoints estão sob `/api/v1`.

O dashboard é servido pela própria API e usa imagens locais de `assets/`. Não
precisa de uma framework ou de pedidos a serviços externos para mostrar as fontes.

---

## Aviso sobre os números de referência

Os valores de referência do enunciado (Secção 6.3) vêm de uma solução nossa corrida com uma **série hidrológica sintética**, porque ainda não descarregámos a série real do SNIRH. Com a série real os números mudam em pormenor. Devemos **voltar a correr** a solução com os dados reais e atualizar as bandas.
