# Problem Set 4 (adapted): Northern Pike (*Esox lucius*) Population Dynamics in the Azibo Reservoir

[Português](PROBLEM_SET.md) · **English**

**Basic Computing · Problem proposal for approval**

**Group:** Francisco Veiga (al82066) · Marco Maceda (al66694)

Based on *Problem Set 4: Simulating the Spread of Disease and Bacteria Population* (6.0002). We keep the structure of the original (classes, inheritance, stochastic simulation, confidence intervals, report) and replace the problem with a real case, with real data and defensible biology.

**Deliverables stated in the problem set:** code and `ps4_azibo_writeup.pdf` (report). The code implemented in this repository has since been organised into modules; this document keeps the academic specification and the skeleton appendix as a reference, not as a description of the current file structure.

> This is a translation of the original Portuguese document. If the two versions differ, the [Portuguese version](PROBLEM_SET.md) prevails.

---

## 1. The question we want to answer

> In the Azibo Reservoir, the pike was introduced in the 1990s and is today an established predator. **Can a selective capture plan reduce the population? And what happens if some pike are harder to catch than others and pass that trait on to their offspring?**

There is no closed-form formula that answers this: the population depends on chance (who dies, who reproduces, what kind of hydrological year comes along). So we **simulate many times** and measure:

1. the mean population over time, with a 95 % confidence interval;
2. the fraction of "shy" (hard to catch) fish before and after the control;
3. the **probability of local extinction** in each scenario, also with a confidence interval.

---

## 2. Real context

| Fact | Value | Source |
|---|---|---|
| Flooded area at full supply level | 410 ha | [R1] |
| Total / usable capacity | 54.47 hm³ / 46.67 hm³ | [R1] |
| Full supply level / minimum operating level | 602 m / 575 m | [R1] |
| Purposes of the dam | Irrigation, water supply and landscape enhancement | [R1] |
| Status | Protected Landscape, managed by the Macedo de Cavaleiros Municipality | [R2] |
| Introduction of exotic species into the wild | Prohibited in the Protected Landscape (art. 11, para. d)) | [R2] |
| Pike in Azibo | Introduced in the 1990s; associated with a marked reduction of cyprinids | [R3] |
| Observed water-level fluctuation (2000–2002 and 2007–2011) | Never exceeded 3 m | [R3] |
| Pike reproduction | In spring, in shallow flooded areas near the shore | [R10] |
| Sensitivity to water during spawning | Level drops expose eggs and juveniles; spring levels associated with year-class strength | [R11], [R12] |
| Density regulation | Cannibalism and density-dependent juvenile mortality | [R6] |
| Longevity | Rarely exceed 12–13 years in the wild | [R4] (citing Raat, 1988) |

**Scale.** `max_pop = 1000` is a **unit of scale**, not a census of pike in Azibo. There is no (that we have found) public pike abundance series for Azibo; therefore we report everything **relative to the pre-control state** (for example, N(59)/N(29)), which makes the conclusions fairly insensitive to this choice.

---

## 3. Files and data

| File | Contents |
|---|---|
| `sim/` | Modular implementation of the model, statistics, simulation and environment |
| `tests/` | Existing unit tests for the reusable modules |
| `plots/plot_helpers.py` | Plotting helper functions |
| `data/azibo_volume_data.csv` | Source series of stored volume |
| `data/azibo_volume_data_clean.csv` | Prepared series used by the application |
| [`azibo_references_and_parameters.en.md`](azibo_references_and_parameters.en.md) | Sources and parameter verification |

### Real data: `azibo_volume_data_clean.csv`

The prepared file contains the stored volume in March and May as a percentage of total capacity (54,470 dam³). The current implementation accepts the headers `ano,mes,volume_pct` or `year,month,vol_pct`.

How we built it:

1. The source series downloaded from the SNIRH portal ([R13]) is in `data/azibo_volume_data.csv`.
2. `scripts/prepare_azibo_data.py` selects the March and May records and computes `volume_pct = 100 * volume_dam3 / 54470`.
3. The application reads `data/azibo_volume_data_clean.csv`; years without observations for both months are left out of the spring index.

This file feeds the model's **environmental forcing** (Problem 4). Years without both months are left out.

---

## 4. The model: general conventions

All the rules below apply to **all** problems. This is where we define what the skeleton docstrings only summarise.

### 4.1 Time

A time step is **one year**. We assume that capture (if any) and reproduction take place in early spring, when pike move to shallow areas to spawn [R10] and become more accessible.

A simulation with `num_steps = 60` returns **60 entries** per trial: entry `0` is the initial population and entry `j` is the population after `j` updates (59 updates in total). The last time point is `t = 59`.

### 4.2 What happens in a year (`update`)

In this exact order:

1. **Natural mortality.** For each fish, in list order, `is_killed()` is called. Those that survive form the list of survivors.
2. **Capture** (only in `ManagedReservoir` with the plan active). For each survivor, in order, a draw decides whether it is captured. Captured fish are removed permanently.
3. **Density.** `pop_density = len(survivors) / max_pop`, computed **after** mortality and capture and **before** reproduction. All survivors count, including immature ones.
4. **Ageing and reproduction.** For each survivor, in order: `grow_older()` and then `reproduce(pop_density, env_factor)`. Those that raise `NoChildException` leave no offspring.
5. **New population** = survivors + recruits. Recruits are born with `age = 0` and do **not** age in this step.

### 4.3 Recruitment

A mature fish (`age >= maturity_age`) has, each year, a probability of producing **one recruit**:

```
p_recruit = birth_prob × (1 − pop_density) × env_factor      (clamped to [0, 1])
```

- `(1 − pop_density)` represents density regulation (cannibalism, competition for shelter and prey) [R6].
- `env_factor` represents the effect of the hydrological year (Problem 4). In a constant environment it equals `1.0`.
- `birth_prob` **is not fecundity**. A mature female lays thousands of eggs (around 20,000 in one studied lake [R7]), but almost all die. `birth_prob` is the expected number of **effective recruits** (survivors to the end of the first year) per mature fish, and it is the parameter we calibrate.

### 4.4 Order of draws (reproducibility)

We only use `random.random()` (and `random.choice` for the environment). So that `random.seed(...)` gives everyone the same results, each method makes **its draws in this order**:

| Method | Draws |
|---|---|
| `SimplePike.is_killed` | If `age >= max_age`, returns `True` **without drawing**. Otherwise, 1 draw: `random.random() < death_prob`. |
| `SimplePike.reproduce` | If `age < maturity_age`, raises `NoChildException` **without drawing**. Otherwise, 1 draw: `random.random() < p_recruit`. |
| `BehavioralPike.reproduce` | Immature: no draw. Draw 1: recruitment success. If successful, draw 2: `random.random() < inherit_prob` (inherits the parent's type). If it did **not** inherit, draw 3: `random.random() < p_shy_base` (the offspring is shy). |
| `ManagedReservoir.update` (capture) | 1 draw per survivor: captured if `random.random() < q`. |

### 4.5 Parameters

| Parameter | Value | Status | Justification |
|---|---|---|---|
| `max_pop` | 1000 | Scale | Unit of scale (Section 2) |
| `initial_pop` | 100 | Scale | 10 % of `max_pop`; fish with `age = 2` |
| `death_prob` | 0.25 | Assumption | Annual natural mortality. An unexploited lake has "low mortality" [R7]; an exploited lake exceeds 50 % [R9]. We test 0.20 to 0.35 |
| `max_age` | 12 | Literature | [R4] |
| `maturity_age` | 2 | Assumption | Range 2–3 years; we test 3 |
| `birth_prob` | 0.75 | **Calibrated** | Problem 4 |
| `gamma` | 0.25 | Assumption | One standard deviation of the hydrological index changes recruitment by ±25 %; we test 0 to 0.35 |
| `p_shy_base` | 0.15 | Assumption | Fraction of shy fish in the undisturbed population |
| `inherit_prob` | 0.5 | Assumption | Behaviour has a heritable component [R4]; 0.5 is an assumed midpoint. We test 0.3 to 0.7 |
| `shy_cost` | 0.15 | Assumption | Reproductive cost of the shy profile. [R4] detected no natural selection on activity, so the cost is small; we test 0 to 0.30 |
| `capture_prob_active` | 0.15 | Literature | Recreational pike exploitation: F = 0.04–0.22 [R4], i.e. 4 %–20 % per year (`u = 1 − e^(−F)`); nets remove < 15 % per year [R9] |
| `capture_prob_shy` | 0.03 | Assumption | Relative vulnerability of 0.2 compared with active fish; direction supported by [R4], [R5] |

---

## 5. Problems

### Problem 1: Base model without control

We implement `SimplePike` and `Reservoir` according to Sections 4.2 to 4.4.

**`SimplePike`**
- `__init__(birth_prob, death_prob, age=0, maturity_age=2, max_age=12)`
- `get_age()`, `grow_older()` (adds 1 to the age)
- `is_killed()`: annual natural mortality and senescence.
- `reproduce(pop_density, env_factor=1.0)`: returns a new `SimplePike` with `age = 0`, or raises `NoChildException`.

**`Reservoir`**
- `__init__(pikes, max_pop)`
- `get_total_pop()`
- `update(env_factor=1.0)`: applies Section 4.2 and returns the total population.

During debugging we use `random.seed(0)` and **remove it before submitting**.

### Problem 2: Natural dynamics (no control, constant environment)

We implement `simulation_without_control` (60 steps, 50 trials) and use `make_one_curve_plot` to draw the mean population.

The function returns a 2D list `populations[i][j]` (trial `i`, time point `j`).

**What we expect to see.** The population grows from 100, levels off near half of `max_pop` (≈ 500) and takes about **20 years** to reach 80 % of the plateau. This is consistent with a predator introduced in the 1990s that already had a detectable impact in the 2000–2011 monitoring [R3].

We include the plot in the report.

### Problem 3: Confidence intervals

We implement, **without** `numpy.std`:

- `calc_pop_avg(populations, t)`: mean across trials at time `t`.
- `calc_pop_std(populations, t)`: **population** standard deviation (divides by `n`).
- `calc_95_ci(populations, t)`: returns `(mean, 1.96 × SEM)` with `SEM = σ / √n`.
- `calc_prop_ci(successes, n)`: returns `(p, lower, upper)`, the 95 % **Wilson** CI for **proportions** (for example, the extinction probability). With `z = 1.96`: centre `= (p + z²/2n) / (1 + z²/n)` and half-width `= z / (1 + z²/n) × √(p(1−p)/n + z²/4n²)`.

We record in the report the 95 % CI of the population **without control** at `t = 29` and `t = 59`.

> **Why Wilson and not Wald (Problem 7).** The Wald CI, `p ± 1.96 × √(p(1−p)/n)`, performs poorly when `p` is close to 0 or 1 and `n` is small: with `p = 0` it returns width 0, which does **not** mean certainty. The Wilson CI is not symmetric around `p` and keeps a positive width in those cases (for example, 0 extinctions in 20 trials gives `[0; 0.161]`).

### Problem 4: Real data and calibration

This is where the real data enter the model.

**4.1 Environmental forcing (real data).**
- `load_spring_index(filename)`: reads the prepared CSV (`data/azibo_volume_data_clean.csv`) and returns a dictionary `{year: volume_pct(May) − volume_pct(March)}`, in percentage points. Only includes years with both months. A spring drop is unfavourable to recruitment [R11]; a rise is favourable [R12].
- `standardize(values)`: returns the *z-scores* (mean 0, population standard deviation 1).
- `tercile_pools(z)`: returns `(unfavourable, favourable)`, i.e. the `len(z)//3` lowest and the `len(z)//3` highest values.
- `env_factor(z, gamma=0.25, lo=0.5, hi=1.5)`: returns `min(hi, max(lo, 1 + gamma × z))`.

**Why we standardise.** In Azibo the water level rarely varies by more than 3 m [R3], so the raw signal is small. There is no published dose-response relationship for this reservoir, so we **assume** `gamma = 0.25` and test the sensitivity in Problem 7.

**4.2 Calibrating `birth_prob`.**
- `fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60)`: for each candidate runs `simulation_without_control`, computes the mean, across trials, of the mean of the **last 10 entries** and returns `(best_b, table)`, where `table` is a list of `(b, mean, absolute_error)`.

**How we justify the target.** We found no public pike abundance series for Azibo to fit by RMSE. We calibrate by **stationarity**: we look for the `birth_prob` that makes the uncontrolled population level off at ≈ 0.5 `max_pop`, given the vital rates from the literature. We then validate against a documented fact (impact within ~10–20 years, Problem 2). Since we report ratios relative to the pre-control state, the choice of target has little weight in the conclusions.

> **Optional extension.** If we obtain a real catch-per-unit-effort series (Municipality, ICNF, IPB), we replace the criterion with an RMSE fit of `birth_prob` and `gamma`.

### Problem 5: Behavioural profiles and partial control plan

Here we replace the "antibiotic resistance" of PS4 with something biologically defensible.

**The idea.** Pike differ consistently in behaviour (activity, exploration, risk-taking). The more **active** ones encounter passive fishing gear (nets, hooks) more often and are caught more often. The more **shy** ones make more use of refuges (deep or structured areas) and escape more. Measured in a real lake, behaviour affected capture probability **independently of size** [R4]. Fishing-induced selection for shy fish (*timidity syndrome*) is a hypothesis supported by several studies [R4], [R5], and selection induced by recreational fishing in pike has also been studied at the level of reproduction [R8]. There is, however, debate about the evolution observed in the wild [R4].

**Mapping from PS4**

| PS4 (bacteria) | This proposal (pike) | Why we changed it |
|---|---|---|
| Antibiotic-resistant | **Shy** profile | Behaviour that is hard to catch, not "immunity" |
| Antibiotic kills 100 % of non-resistant | Capture with probability `q < 1` per type | No capture is complete; < 15 % per year in documented cases [R9] |
| Non-resistant die with `death_prob / 4` | Shy fish have a **reproductive cost** `shy_cost` | Realistic trade-off between risk and growth/reproduction |
| Density-dependent mutation | Inheritance with probability `inherit_prob`, **independent of density** | Density dependence had no biological basis |

**`BehavioralPike(SimplePike)`**
- `__init__(birth_prob, death_prob, shy, inherit_prob, p_shy_base, shy_cost, age=0, maturity_age=2, max_age=12)`
- `get_shy()`
- `reproduce(pop_density, env_factor=1.0)`: `p_recruit` as in Section 4.3, **multiplied by `(1 − shy_cost)` if the fish is shy**. The offspring inherits the type with probability `inherit_prob`; otherwise it is shy with probability `p_shy_base` (order of draws in Section 4.4).
- `is_killed()` is inherited: natural mortality is the same for both types.

**`ManagedReservoir(Reservoir)`**
- `__init__(pikes, max_pop, capture_prob_active, capture_prob_shy)`
- `activate_control_plan()`: switches the plan on.
- `get_shy_pop()`: number of shy fish.
- `update(env_factor=1.0)`: Section 4.2, with the capture step **only if the plan is active**. An active fish is captured with probability `capture_prob_active`; a shy one with `capture_prob_shy`.

### Problem 6: Scenarios A and B with real hydrological years

We implement `simulation_with_control` and run two scenarios. Instead of inventing birth rates, **the scenarios come from the real data** of Problem 4.

- **Scenario A (favourable years):** at each step `z` is drawn from the **upper** tercile of the index series.
- **Scenario B (unfavourable years):** `z` is drawn from the **lower** tercile.

**`simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30, ...)`** returns `(populations, shy_populations)`, two 2D lists. In each trial:

1. Create `initial_pop` `BehavioralPike` with `age = 2`, each shy with probability `p_shy_base` (1 draw per fish).
2. Record entry 0.
3. For `u = 1 … num_steps − 1`: if `u == control_step`, switch the plan on; draw `z = random.choice(env_pool)`; call `update(env_factor(z, gamma))`; record total and shy.

Therefore, **29 updates without control and 30 with control**. The first effect of the plan appears in entry 30.

For each scenario (50 trials):
- we draw a plot with `make_two_curve_plot` (total population and shy population);
- we compute **4 confidence intervals at 95 %** at `t = 59` (total and shy, for A and B);
- we estimate the **extinction probability** (`N(59) = 0`) with `calc_prop_ci`;
- we compute the ratio `N(59) / N(29)` and the share of shy fish at `t = 29` and `t = 59`.

**What we expect to see.** Before the control, A levels off at a much higher plateau than B. After the control, the population declines in both scenarios. In A the decline is gradual and the population survives; in B it may approach extinction. The share of shy fish increases in both (reference values in Section 6.3).

### Problem 7: Report and discussion

In `ps4_azibo_writeup.pdf` we include the **3 plots** (Problem 2 and the two from Problem 6), the CIs, and we answer the questions below.

**Comparison between scenarios A and B**
1. What happens to the total population **before** the control?
2. What happens to the shy subpopulation **before** the control?
3. What happens to the total population **right after** and **in the long run** after the control?
4. What happens to the shy subpopulation after the control, and what are the implications for the real management of Azibo?

**Further analysis**
5. **Extinction.** What is the extinction probability in A and in B, with CI? Why is the Wald CI misleading when `p = 0`, and what changes with the Wilson CI we use? What other improvements would be possible (for example, more trials)?
6. **Sensitivity.** In the all-years scenario (full `env_pool`), we vary **one parameter at a time** and record `N(59)/N(29)`: `shy_cost ∈ {0, 0.15, 0.30}`, `capture_prob_shy ∈ {0.03, 0.08}`, `gamma ∈ {0, 0.25}`, `death_prob ∈ {0.20, 0.25, 0.30}`. Which parameter weighs the most? What happens with `gamma = 0`?
7. **Alternative plan.** We add the argument `drawdown_factor` (default `1.0`) that multiplies `env_factor` **from `control_step` onwards**, to model a controlled lowering of the water level during the spawning season, which exposes eggs and juveniles [R11]. We compare "capture only", "drawdown only" (`0.6`) and "both" in A, B and the full scenario. This measure is hypothetical and must be reconciled with irrigation and water supply [R1] and with the management of the Protected Landscape [R2].
8. **Limitations.** What does the model ignore? (sexes, size and growth, prey and cyprinids, migration, binary behaviour type, assumed `gamma` and `shy_cost`, no abundance series for validation.)

---

## 6. Tests (reference specification)

The tests described in this section are the originally proposed specification. The current implementation has tests in `tests/`; the statistical section below documents old reference values based on a synthetic series, not results recomputed with the current data.

### 6.1 Test series (synthetic)

The tests use a **synthetic** series of 30 *z-scores*, for testing only. **It does not represent Azibo.**

```python
import random, math

def make_test_pool(seed=12345, n=30):
    r = random.Random(seed)
    zs = [r.gauss(0, 1) for _ in range(n)]
    m = sum(zs) / n
    sd = math.sqrt(sum((z - m) ** 2 for z in zs) / n)
    return [(z - m) / sd for z in zs]
```

### 6.2 Unit tests (deterministic, no tolerances)

| ID | Checks | Expected |
|---|---|---|
| U1 | `calc_pop_avg([[10,1],[14,3]], 0)` | `12.0` |
| U2 | `calc_pop_std` on the same input | `2.0` |
| U3 | `calc_95_ci` on the same input | `(12.0, 2.7719…)` |
| U4 | `calc_prop_ci(30, 100)` / `calc_prop_ci(0, 20)` | `(0.3, 0.2189…, 0.3959…)` / `(0.0, 0.0, 0.1611…)` |
| U5 | `SimplePike(1.0, 0.0, age=2).reproduce(0.0)` | returns a `SimplePike` with `age == 0` |
| U6 | Fish with `age = 1` (`maturity_age = 2`) | raises `NoChildException` |
| U7 | `reproduce(1.0)` (density 1) | raises `NoChildException` |
| U8 | `is_killed` with `death_prob` 1 / 0 | `True` / `False` |
| U9 | `is_killed` with `age = 12` and `death_prob = 0` | `True` |
| U10 | `is_killed` with `age = 11` and `death_prob = 0` | `False` |
| U11 | `Reservoir` with 5 fish `age=1`, `birth_prob=1`, `death_prob=0`, `max_pop=10**9` | `update() == 10` |
| U12 | Same, but with `age=0` | `update() == 5` (they age, still immature) |
| U13 | Same as U11, but with `death_prob=1` | `update() == 0` |
| U14 | 5 fish `age=3`, `birth_prob=1`, `max_pop=5` | `update() == 5` (density 1, no recruits) |
| U15 | `BehavioralPike`, `inherit_prob=1`, active / shy | active / shy offspring |
| U16 | `inherit_prob=0`, `p_shy_base` = 0 / 1 | active / shy offspring |
| U17 | Shy with `shy_cost=1` | raises `NoChildException`; an active fish with `shy_cost=1` reproduces |
| U18 | `ManagedReservoir` (10 active + 10 shy, `birth_prob=0`, `death_prob=0`), plan **off**, `q_active=1`, `q_shy=0` | `update() == 20` |
| U19 | Same as U18 with plan **on** | `update() == 10` and `get_shy_pop() == 10` |
| U20 | `env_factor(0)`, `(1)`, `(-1)`, `(-3)`, `(3)` | `1.0`, `1.25`, `0.75`, `0.5`, `1.5` |
| U21 | `standardize` | mean 0 and population standard deviation 1 |
| U22 | `tercile_pools([1.0 … 9.0])` | `([1,2,3], [7,8,9])` |

### 6.3 Statistical tests (fixed seed, with tolerances)

Each test does `random.seed(0)` and 50 trials. The bands come from a reference solution run with **10 seeds** and widened, because two correct implementations differ only by noise. Scenario A uses `tercile_pools(make_test_pool())[1]` and B uses `[0]`.

| ID | Situation | Quantity | Accepted band | Reference (seed 0) |
|---|---|---|---|---|
| S1 | No control, `birth_prob=0.75`, constant environment | mean at `t=29` | 455 – 495 | 472 ± 10 |
| S2 | Same | mean at `t=59` | 495 – 530 | 512 ± 7 |
| S3 | Calibration: `fit_birth_prob([0.60, …, 0.95], 500, 30)` | `best_b` | 0.70, 0.75 or 0.80 | 0.75 |
| S4 | Scenario A | mean at `t=29` | 625 – 685 | 649 ± 13 |
| S5 | Scenario A | total at `t=59` | 200 – 250 | 220 ± 12 |
| S6 | Scenario A | shy at `t=59` | 50 – 72 | 58 ± 5 |
| S7 | Scenario A | P(extinction) | ≤ 0.04 | 0.00 |
| S8 | Scenario B | mean at `t=29` | 175 – 215 | 193 ± 11 |
| S9 | Scenario B | total at `t=59` | 6 – 17 | 10.6 ± 2.3 |
| S10 | Scenario B | P(extinction) | 0.02 – 0.22 | 0.10 ± 0.08 |
| S11 | A vs B | `N(59)/N(29)` | A > B | 0.34 vs 0.055 |
| S12 | A and B | share of shy fish | higher at `t=59` than at `t=29` | A: 0.14 → 0.26; B: 0.14 → 0.32 |

Calibration values (seed 0, 30 trials, mean of the last 10 entries): `b = 0.60 → 286`, `0.65 → 367`, `0.70 → 453`, **`0.75 → 508`**, `0.80 → 558`, `0.85 → 604`, `0.90 → 651`, `0.95 → 683`.

> **Warning.** These values use the synthetic series. With the real SNIRH series the numbers change in detail (the thirds of favourable and unfavourable years will be different), but the order of magnitude and the relationships (S11, S12) should hold.

**Indicative values for the alternative plan (Problem 7, question 7).** Synthetic series, 40 trials, ratio `N(59)/N(29)`:

| Scenario | Capture only | Drawdown only (`0.6`) | Both |
|---|---|---|---|
| A | 0.34 | 0.37 | 0.03 |
| B | 0.05 | 0.11 | ≈ 0 (extinction in 34/40) |
| All years | 0.15 | 0.22 | 0.01 |

---

## 7. Submission and assessment

**Estimated workload:** 10–14 hours per group (suggestion to be adjusted by the instructor).

**Proposed assessment criteria (100 points):**

| Part | Points |
|---|---|
| Problem 1: base classes | 15 |
| Problem 2: simulation without control and plot | 10 |
| Problem 3: statistics (including proportion) | 10 |
| Problem 4: real data and calibration | 15 |
| Problem 5: behavioural profiles and control plan | 15 |
| Problem 6: scenarios A and B, CIs and extinction | 15 |
| Problem 7: report and discussion | 20 |

**Before submitting:**
1. Remove `random.seed(...)` from the code.
2. Run the code and the tests without errors.
3. The report is a **PDF** (not `.doc` or `.docx`) with the 3 plots, the CIs, the extinction probability and the answers to questions 1–8.

---

## 8. References

- **[R1]** APA/INAG, *Ficha da Barragem do Azibo* (Azibo dam fact sheet): <https://cnpgb.apambiente.pt/gr_barragens/gbingles/FichasIng/AzibofichaIng.htm>
- **[R2]** Regulatory Decree no. 13/99, of 3 August (Azibo Reservoir Protected Landscape): <https://faolex.fao.org/docs/pdf/por23177.pdf>
- **[R3]** Geraldes, A. M.; Afonso, S. (2014). *Environmental forcing of crustacean zooplankton in a Mediterranean reservoir (River Douro watershed)*. XVII Congress of the Iberian Association of Limnology: <https://bibliotecadigital.ipb.pt/entities/publication/5f55b082-0672-483a-bc15-2109a2c9578c>
- **[R4]** Monk, C. T. et al. (2021). *The battle between harvest and natural selection creates small and shy fish*. PNAS 118(9): <https://doi.org/10.1073/pnas.2009451118>
- **[R5]** Klefoth, T. et al. (2017). *Toward a mechanistic understanding of vulnerability to hook-and-line fishing: boldness as the basic target of angling-induced selection*. Evolutionary Applications 10: <https://doi.org/10.1111/eva.12504>
- **[R6]** Hühn, D. et al. (2014). *Natural recruitment, density-dependent juvenile survival, and the potential for additive effects of stock enhancement: an experimental evaluation of stocking northern pike fry*: <https://www.agrar.hu-berlin.de/de/institut/departments/dntw/jp_bfm/publ_html/Huehn_et_al-_2014>
- **[R7]** Mosindy, T., *The ecology of northern pike, Esox lucius, in Savanne Lake, Ontario*: <https://core.ac.uk/download/84406165.pdf>
- **[R8]** Arlinghaus, R.; Matsumura, S.; Dieckmann, U. (2009). *Quantifying selection differentials caused by recreational fishing: application to reproductive investment in pike*. Evolutionary Applications 2: <https://www.agrar.hu-berlin.de/de/institut/departments/dntw/jp_bfm/publ_html/EvoAppl20092>
- **[R9]** Minnesota DNR, Fisheries Research Unit (Brainerd), report on the removal of small pike by netting: <https://www.lrl.mn.gov/docs/pre2003/other/920486.pdf>
- **[R10]** FishBase, *Esox lucius*: <https://fishbase.se/summary/258>
- **[R11]** Wilcox, D. E. (1979). *The effect of various water level regimes on fish production in the Leech Lake Reservoir*: <https://www.lrl.mn.gov/docs/pre2003/other/800399.pdf>
- **[R12]** Smith, B. M. et al. (2007). *Year-class formation of upper St. Lawrence River northern pike*. NAJFM 27: <https://pubs.usgs.gov/publication/70029975>
- **[R13]** SNIRH: <https://snirh.apambiente.pt>. Weekly reservoir bulletin (includes Azibo, 54,470 dam³): <https://apambiente.pt/sites/default/files/_SNIAMB_Agua/DRH/MonitorizacaoAvaliacao/BoletimAlbufeiras/Semanal.pdf>

**Detailed parameter verification:** [`azibo_references_and_parameters.en.md`](azibo_references_and_parameters.en.md)

---

## Appendix A: `ps4_azibo.py` skeleton

```python
# Problem Set 4 (adapted): Northern pike population dynamics in the Azibo Reservoir
# Name: Francisco Veiga (al82066), Marco Maceda (al66694)

import csv
import math
import random

from plot_helpers import make_one_curve_plot, make_two_curve_plot


class NoChildException(Exception):
    """The fish left no offspring this year."""


# ---------------------------------------------------------------- Problem 1
class SimplePike(object):
    def __init__(self, birth_prob, death_prob, age=0, maturity_age=2, max_age=12):
        # TODO
        pass

    def get_age(self):
        # TODO
        pass

    def grow_older(self):
        """Adds 1 to the age."""
        # TODO
        pass

    def is_killed(self):
        """If age >= max_age: True, without drawing.
        Otherwise: 1 draw, random.random() < death_prob."""
        # TODO
        pass

    def reproduce(self, pop_density, env_factor=1.0):
        """Immature (age < maturity_age): NoChildException, without drawing.
        Mature: p = birth_prob * (1 - pop_density) * env_factor, clamped to [0, 1];
        1 draw, random.random() < p. Returns SimplePike(age=0) or raises NoChildException."""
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
        """Section 4.2: (1) mortality, (2) density, (3) grow_older + reproduce,
        (4) new list = survivors + recruits. Returns the total population."""
        # TODO
        pass


# ---------------------------------------------------------------- Problem 2
def simulation_without_control(num_trials=50, num_steps=60, birth_prob=0.75,
                               death_prob=0.25, max_pop=1000, initial_pop=100):
    """Constant environment (env_factor = 1.0). initial_pop SimplePike with age=2.
    Returns populations[i][j], with num_steps entries per trial (entry 0 = initial).
    Ends with make_one_curve_plot."""
    # TODO
    pass


# ---------------------------------------------------------------- Problem 3
def calc_pop_avg(populations, t):
    # TODO
    pass


def calc_pop_std(populations, t):
    """Population standard deviation (divides by n), without numpy.std."""
    # TODO
    pass


def calc_95_ci(populations, t):
    """Returns (mean, 1.96 * SEM)."""
    # TODO
    pass


def calc_prop_ci(successes, n):
    """95 % Wilson CI. Returns (p, lower, upper)."""
    # TODO
    pass


# ---------------------------------------------------------------- Problem 4
def load_spring_index(filename):
    """Reads ano,mes,volume_pct. Returns {year: volume_pct(month=5) - volume_pct(month=3)},
    only for years with both months."""
    # TODO
    pass


def standardize(values):
    """z-scores: mean 0, population standard deviation 1."""
    # TODO
    pass


def tercile_pools(z):
    """Returns (unfavourable, favourable): the len(z)//3 smallest and the len(z)//3 largest."""
    # TODO
    pass


def env_factor(z, gamma=0.25, lo=0.5, hi=1.5):
    """min(hi, max(lo, 1 + gamma * z))."""
    # TODO
    pass


def fit_birth_prob(candidates, target_pop=500, num_trials=30, num_steps=60):
    """For each b: simulation_without_control; mean across trials of the mean of the
    last 10 entries. Returns (best_b, [(b, mean, absolute_error), ...])."""
    # TODO
    pass


# ---------------------------------------------------------------- Problem 5
class BehavioralPike(SimplePike):
    def __init__(self, birth_prob, death_prob, shy, inherit_prob, p_shy_base,
                 shy_cost, age=0, maturity_age=2, max_age=12):
        # TODO
        pass

    def get_shy(self):
        # TODO
        pass

    def reproduce(self, pop_density, env_factor=1.0):
        """Like SimplePike.reproduce, with p multiplied by (1 - shy_cost) if shy.
        Draw 1: success. Draw 2 (if successful): random.random() < inherit_prob
        => offspring of the same type. Otherwise, draw 3: random.random() < p_shy_base
        => shy offspring. Returns BehavioralPike(age=0) or raises NoChildException."""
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
        """Section 4.2: (1) mortality, (2) capture if the plan is active
        (1 draw per survivor), (3) density, (4) grow_older + reproduce,
        (5) survivors + recruits. Returns the total population."""
        # TODO
        pass


# ---------------------------------------------------------------- Problem 6
def simulation_with_control(num_trials, env_pool, num_steps=60, control_step=30,
                            birth_prob=0.75, death_prob=0.25, max_pop=1000,
                            initial_pop=100, inherit_prob=0.5, p_shy_base=0.15,
                            shy_cost=0.15, capture_prob_active=0.15,
                            capture_prob_shy=0.03, gamma=0.25, drawdown_factor=1.0):
    """Returns (populations, shy_populations). In each trial: initial_pop BehavioralPike
    with age=2 (shy with prob. p_shy_base); entry 0; for u = 1..num_steps-1:
    if u == control_step switch the plan on; z = random.choice(env_pool);
    update(env_factor(z, gamma)) [x drawdown_factor if u >= control_step, Problem 7];
    record total and shy. Ends with make_two_curve_plot."""
    # TODO
    pass


# ---------------------------------------------------------------- Reference calls
if __name__ == "__main__":
    # random.seed(0)  # for debugging only; remove before submitting

    # Problem 2
    populations = simulation_without_control()
    # Problem 3: calc_95_ci(populations, 29) and calc_95_ci(populations, 59)

    # Problem 4
    index = load_spring_index("data/azibo_volume_data_clean.csv")
    z = standardize(list(index.values()))
    unfavourable, favourable = tercile_pools(z)

    # Problem 6
    pop_A, shy_A = simulation_with_control(50, favourable)      # Scenario A
    pop_B, shy_B = simulation_with_control(50, unfavourable)    # Scenario B
```
