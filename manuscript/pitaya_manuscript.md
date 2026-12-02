# When does a flowering forecast pay off? Decomposing an adaptive supplemental-lighting controller for pitaya using observed bud development and site weather

**Author:** Varun V Rao, Department of Computer Science and Engineering, M. S. Ramaiah Institute of Technology, Bengaluru, India
**Guide:** Mrs. Pallavi N

> **Draft status.** Items marked **[VERIFY]** must be checked against the original source before submission. Rows and numbers marked **†** come from the earlier analysis scripts and are **not produced by the released build** (`pitaya-flowering`, `make all`); re-run or remove them. Sections 3.4, 3.5, 4.3 to 4.5 and the whole lighting study are a *simulation*: no light or energy was measured.

---

## Abstract

Supplemental night lighting is used widely to induce off-season flowering in pitaya (*Hylocereus* spp.), but it is applied on fixed calendar schedules rather than in response to the state of the crop. Prediction-driven control is an obvious remedy, and several machine-learning flowering models have been proposed for this purpose. It has not been established how accurate such a forecast must be, or which part of an adaptive controller actually produces any saving.

We address both questions using an open phenological dataset of 3,012 pitaya bud measurements from nine treatment-by-replication groups in the Ecuadorian Amazon, together with two years of observed daily weather for the same site. We first benchmark about thirty forecasting models under leave-one-group-out validation with bootstrap confidence intervals, then embed the resulting forecast accuracy in a simulated lighting controller and decompose the controller into its components.

Three findings follow. First, no model in the pre-specified set beats a simple growth curve: the best hybrid reaches a mean absolute error of 2.45 mm against 2.82 mm for curve-ratio scaling, and no paired confidence interval lies below zero. Reported next-stage accuracy of 98.4% is reproduced exactly by a lookup table of stage against sampling day, and is not inflated by the choice of validation split. Second, bud length grows exponentially at 0.20 to 0.21 per day, doubling every 3.3 to 3.4 days, with no difference between support systems, and the growth curve has not saturated by anthesis. Third, in a steady-state simulation under observed site weather, adaptive lighting uses 60% fewer lamp-nights per flowering cycle than continuous lighting, but only 0.8% fewer than a rule that simply switches the lamps off when a bud appears, and anthesis-forecast error up to three days changes lamp use by under 0.3 lamp-nights per cycle. A value-of-information analysis locates the remaining headroom of 2.5 lamp-nights per cycle: under the primary gate, observing when a plot is ready to be induced again recovers 98.5% of it, and so does knowing each plot's post-flowering rest length together with its anthesis delay, because once emergence is seen those two fix the moment of readiness. The rest length alone recovers 91%; the anthesis delay and the induction requirement recover nothing. A temperature gate contributes little at this warm-night site; a sensitivity analysis with the published day/night temperature requirement changes the size of the gate's effect but not the conclusion that the anthesis forecast adds nothing.

The practical implication is that the value of prediction for lighting control lies in knowing when a plant is ready to be induced again, before a bud is visible, and not in forecasting anthesis once it is. We release the data pipeline, benchmark and simulator.

**Keywords:** pitaya, *Hylocereus*, flowering phenology, supplemental lighting, value of information, forecast error, leave-one-group-out validation, agricultural decision support

---

## 1. Introduction

Pitaya (*Hylocereus* spp.) flowers under long days. In subtropical production regions the natural photoperiod falls below the critical day length of roughly 12 hours for much of the year, and growers extend it with night lighting to obtain off-season flowers, which command substantially higher prices. The practice is now widespread: on Hainan Island alone, supplemental lighting spread across pitaya plantations between 2014 and 2022 [1]. Reported regimes cluster around 4 to 6 hours of night lighting, with lamps ranging from 15 W LEDs to 100 W incandescent bulbs, applied for weeks at a time [2].

These regimes are set by the calendar, not by the crop. A recent review of LED supplemental lighting in pitaya describes current practice as "somewhat blind" and notes the absence of a theoretical basis for choosing when to light (Xiong 2019, cited in [2]). Because lamps are the dominant energy cost of off-season production, a controller that lit only when lighting would change the outcome is an attractive target, and the obvious ingredient is a flowering forecast. Machine-learning models for pitaya flower-bud prediction have been proposed, and computer-vision models now detect bud, blossom and wilted stages in the field [3] and flowers and fruit under occlusion [25].

What is missing is the link between the two. A forecast is only useful to a controller if the decision it informs is sensitive to the forecast being right. That sensitivity has never been quantified for pitaya, and the question is not rhetorical: in greenhouse climate control, replacing perfect weather forecasts with realistic ones barely changed operational performance [4]. A forecasting model can be accurate and still be worthless to the decision it was built for.

This paper asks three questions of an open pitaya phenology dataset and its site weather.

1. **How well can bud development actually be forecast, measured honestly?** We benchmark about thirty model configurations, including residual hybrids and stacked ensembles, against explicit baselines under grouped validation with confidence intervals.
2. **How much forecast accuracy does a lighting controller need?** We embed a range of forecast errors, spanning and exceeding the accuracy achieved above, in a simulated controller driven by observed site weather.
3. **Which component of an adaptive controller produces the saving, and which information would add to it?** We decompose the controller into state triggering, a temperature gate and a forecast, measure each separately, and compute the expected value of perfect information for each uncertain quantity.

Our contributions are: (C1) a leakage-aware benchmark showing that no model, hybrid or ensemble in the pre-specified set beats a growth-curve baseline on this dataset, and that a widely reported form of high accuracy is reproduced by a calendar lookup; (C2) a parametric growth model with bootstrap intervals and a null result for support system; (C3) a value-of-forecast analysis showing that lamp use is insensitive to anthesis-forecast error across the entire plausible range, and a value-of-information decomposition showing that the remaining headroom belongs to knowing when each plot becomes ready to be induced again, which in practice means its post-flowering rest length, and not to the anthesis delay or the induction requirement; and (C4) a site-climate counterfactual for the temperature gate, with a sensitivity analysis under the published day/night requirement. We emphasise at the outset that the lighting study is a simulation grounded in published response parameters, and reports relative differences under stated assumptions rather than predicted field savings.

---

## 2. Related work

> **Sourcing note.** Every paper below was located through a semantic search of peer-reviewed
> indexes and read at abstract level. Quantitative values are taken from the abstracts, which
> state them explicitly. Full texts should be consulted before submission for any value that
> enters a table. Items still marked **[VERIFY]** could not be confirmed even at abstract level.

### 2.1 Photoperiodic control of flowering in pitaya

Pitaya is a long-day plant whose natural flowering season is restricted to the long-day
months. Jiang et al. [5] established the basic photoperiodic response in *Hylocereus* sp. in
Taiwan: shortening summer daylength to 8 h suppressed floral bud development at the distal
areoles, night-breaking between the September equinox and the winter solstice induced bud
formation, and the critical daylength is approximately 12 h. They also showed that the
night-breaking duration needed for flower differentiation is longer in cooler seasons — four
weeks sufficed in late autumn, against three months in winter and early spring.

Jiang [6] quantified that duration effect directly, comparing 4, 2, 1 and 0.5 h of
night-breaking. In late autumn the accumulated number of flowering shoots rose with duration
and 0.5 h failed to reach 50% flowering; time to 50% flowering was 35 days across the 1–4 h
treatments. In late spring, shoots were more responsive and the shortest time to 50%
flowering was 28 days under 4 h. These 28–35 day figures are the basis for the induction
period used in our simulation.

Temperature gates this response. Chu and Chang [7], working on potted *H. undatus* 'VN White'
in phytotrons under an inductive 14/10 h photoperiod — the same species as the dataset
analysed here — found that reproductive buds did not emerge at 25/15 °C or 27/17 °C day/night,
and emerged only once temperature reached 29/19 °C, which they identify as the minimum
requirement, with 32/22 °C optimal. Plants required nine weeks at 29/19 °C for emergence, and
temperature had no effect on vegetative bud emergence. Our main simulation gates on night
temperature alone; Section 4.4 tests this day/night pair as a sensitivity analysis and explains
why it is not used as the primary gate.

Jiang et al. [8] described the underlying bud staging, dividing pre-emergence development
into stages 0–3 and showing that bracteole differentiation is independent of daylength but
strongly influenced by temperature. Higher-stage buds respond more readily to night-breaking
but are more vulnerable to chilling injury, which led the authors to recommend that
night-breaking be combined with night-temperature elevation rather than applied alone.

Genotype matters as well. Tran et al. [9] screened thirty red pitaya cultivars and clones
under 4 h of night-breaking with 100 W incandescent bulbs through the 2013–14 Taiwanese
winter. Twenty-three responded, with time from treatment to flowering initiation ranging from
33 to 48 days. Their reported floral stage duration of 21–26 days is a useful external check
on the 19–21 day bud-to-anthesis interval observed in our dataset.

Xiong et al. [10] induced winter flowering in red-fleshed *H. polyrhizus* 'Jindu No. 1' in
Hainan with 5 h of nightly LED light from January to March, and report that sufficient
supplementary light induces flowering when the minimum air temperature is at least 15 °C, and
that flowers reached full bloom about 20–25 days after buds appeared. They also sequenced
stem tissue at four stages, three replicates each (GEO GSE125083): unlit controls (NL), lit
plants not yet flowering (L0), flower buds (L1) and one week after budding (L2). This is the
closest existing evidence that a lit plant passes through a pre-emergence state that differs
from an unlit one: at L0, before any bud was visible, a CONSTANS-related gene was already
significantly down-regulated relative to NL. The evidence for that state is thin. L0 and NL
differed by only 139 differentially expressed genes (51 up, 88 down), against 12,352 between
NL and the bud stage; *FT* was not significantly expressed at L0; the transcriptome was
assembled de novo; and 13 genes were checked by qRT-PCR. The readiness state that our
value-of-information analysis prizes (Section 4.5) is therefore detectable only faintly, in a
different species, at a single pre-emergence sampling point, and nothing yet shows that it can
be read in the field before a bud emerges.

Field imaging does not close that gap. Camera-based detectors for dragon fruit now locate
flowers in low light [3] and flowers and fruit under occlusion by stems and foliage [25].
Both detect organs that are already visible, from the bud onward. In our simulator, emergence
is the point at which the rule-based policy already stops lighting, so detection at or after
emergence adds no information that the policy lacks (Section 4.5). What such systems would
need to supply is a signal that a plot is ready to respond again, and Table 7c shows that a
signal of that kind is useful only if its false-positive rate is very low.

### 2.2 Lighting practice, lamp technology and energy

The practical literature is concerned chiefly with lamp choice and energy. Chen et al. [2]
review physiological mechanisms and technical strategies for LED supplemental lighting in
pitaya and recommend red, blue and far-red light with a 4–6 h photoperiod. The same review
characterises current field practice as lacking a theoretical basis for selecting when to
light, which is the gap this study addresses.

Nguyen et al. [11] surveyed Vietnamese growers and found incandescent lamps prevalent, with
correspondingly heavy electricity consumption. They designed 20 W compact fluorescent lamps
with emission concentrated in the red and far-red, and tested them across seven field
experiments in three provinces; one prototype matched or exceeded a 60 W incandescent control
in six of the seven. Chien et al. [12] compared 100 W incandescent against 23 W compact
fluorescent bulbs inside net-houses and open fields for 'Da Hong' red-fleshed pitaya, finding
that net-house cultivation with incandescent lighting advanced floral bud emergence by at
least two weeks in spring and produced the most flowering waves.

What these studies share is a fixed lighting schedule. Duration and lamp type are optimised;
the decision of which nights to light is not.

### 2.3 Automated lighting control for dragon fruit

Two recent systems automate the lamps themselves. Kafriandeni et al. [13] built a NodeMCU
ESP32 controller with a light-dependent resistor and relay, switching lamps when measured
light intensity falls below a threshold, with Firebase and Flutter for monitoring; they report
92.47% agreement between sensor-driven actions and the intended control logic over 5,131
recorded observations. Yuwono et al. [14] integrated an ESP32 lighting controller with a
100 Wp dual-axis tracking photovoltaic module and evaporative panel cooling, delivering
400 lux of red-blue LED light for 6 h nightly; they report floral buds within 5–7 days of
treatment against 10–14 days for manual methods, with no induction in untreated controls over
22 days.

The earliest dedicated pitaya controller is that of Bian et al. [15], who designed and
applied an intelligent supplemental-light controller for pitaya based on PLC technology
**[VERIFY at abstract level: control logic and field results]**.

All three are reactive or scheduled. The first responds to ambient light, the second to a fixed nightly
schedule. None forecasts plant development, and none examines whether a forecast would
change the decision. Our work is complementary rather than competing: we ask what a predictive
layer added to such a controller would be worth.

### 2.4 Predictive lighting control in protected horticulture

Predictive control of supplemental light is well developed for greenhouse crops. Mosharafian
et al. [16] formulate LED supplemental lighting as a constrained optimisation that minimises
electricity cost subject to the crop's daily light integral requirement, using Markov chains
to predict sunlight and incorporating variable electricity pricing. Serale et al. [17] report
19.4% cost savings from a supervisory predictive strategy deployed on a one-hectare
greenhouse over 80 days. Van Iersel and Gianino [18] show that adaptive LED control reduces
the energy cost of supplemental lighting, and Afzali et al. [19] extend predictive control to
an IoT-enabled implementation. More recently, Nam and Ferrarezi [20] drive supplemental
lighting from chlorophyll fluorescence measurements in greenhouse lettuce, improving energy
use efficiency.

Across this body of work the predicted quantity is environmental — sunlight, weather or
electricity price — or an instantaneous physiological signal. We are not aware of a
supplemental-lighting controller in any crop that is driven by a forecast of plant
developmental state.

### 2.5 Forecast error and the value of prediction

Whether a forecast improves a decision is a separate question from whether it is accurate.
The closest methodological precedent is Kuijpers et al. [4], who modelled 48-hour
weather-forecast error in automatic greenhouse climate control and found that operational
performance under realistic forecasts fell only marginally short of performance under perfect
forecasts. Their result concerns weather forecasts driving climate control. The analogous
question for a phenological forecast driving a lighting decision has not, to our knowledge,
been asked in any crop, and it is the question this paper addresses.

### 2.6 Validation practice in small-sample phenology

High reported accuracies are common in small-sample phenology modelling, and the usual
explanation offered is optimistic validation that allows correlated records to fall on both
sides of a split. We test that explanation directly rather than assuming it, and find a
different cause: a confound between the observation protocol and the predicted variable that
grouped validation does not expose.

---
## 3. Methods

### 3.1 Data

Bud-development data come from the open Mendeley Data record *Phenological and fruit quality evaluation of red pitahaya (Hylocereus undatus)* (Vargas, DOI 10.17632/b5wjz4s77j.1, CC BY 4.0), which appears to accompany the study in *Horticulturae* 12(9):1168 [21] **[VERIFY: the authors' names, that the two are linked, and that this spreadsheet is the deposited file; the record's file list was empty when checked]**. The study site is La Joya de los Sachas, Orellana, Ecuador. Three support systems were compared in a randomised block design with three replications: *Spondias mombin* (jobo) live stakes, *Erythrina* sp. live stakes and concrete stakes. Each Treatment × Replication combination is one group, giving nine groups.

We used the phenology sheet ("Phase 5", extended BBCH stages 510 to 519, from bud emergence to anthesis):

- 3,012 shoot-level measurements of bud length and diameter at 10 sampling days after bud emergence: days 0, 2, 5, 7, 10, 12, 14, 16, 19 and 21 (1,176 rows for jobo stakes, 836 for *Erythrina*, 1,000 for concrete; the sheet labels one row in each of the last two as "Hobo Support", which we left unchanged).
- Sampling is irregular. Day 10 has only three rows (one per treatment), day 7 has 666 rows against 210 at day 5, and day 21 has no data for *Erythrina* stakes.
- BBCH stage is almost a function of the sampling day (Table 1). The only overlap is day 19, where 209 rows are stage 518 and 125 are stage 519 (37.4% of day-19 rows have reached anthesis, stage 519). All buds are at stage 519 by day 21.

**Table 1.** Stage by sampling day (rows).

| Day | 0 | 2 | 5 | 7 | 10 | 12 | 14 | 16 | 19 | 21 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Stage | 510 | 511 | 513 | 514 | 515 | 515 | 515 | 517 | 518 (209), 519 (125) | 519 |

Two derived data sets were built.

1. **Group-level series.** For each group and day we took the mean length, mean diameter, row count and modal stage, giving 80 group-day records. Using the previous two records as lags gave **62 samples** (Task 1, Section 3.3).
2. **Bud-level pairs.** Buds were identified by group, branch number and shoot number. Bud-days whose identifier was not unique were excluded. Early-forecast pairs (length and diameter at days 0, 2 and 5 → length at day 14 or 19) gave **n = 138** (day 14) and **n = 106** (day 19). Day 7 could not be used as an input, because it was recorded on mostly different buds than days 0 to 5.

We tested the effect of support system on bud length at days 7, 12, 16 and 19 with a one-way ANOVA on the three replicate means per treatment (n = 3 per treatment; low power) **[†: not run by the released build]**.

### 3.2 Growth model

Bud length was modelled against days after emergence. We fitted (i) an exponential model, ln(L) = a + rt, by least squares on the log scale, where r is the relative growth rate, and (ii) a three-parameter Gompertz model, L = A exp(-b exp(-kt)), by non-linear least squares. Confidence intervals for r come from 600 bootstrap resamples of the groups within each treatment. Models were fitted separately for each support system.

### 3.3 Forecasting benchmark

**Tasks.**

- **Task 1: next length.** Predict the mean length at the next group-day from the lag features (current and previous length, length change, diameter, row count, current and next sampling day, gap, index, treatment); n = 62.
- **Task 2: early bud forecast.** Predict the length of an individual bud at day 14 (n = 138) or day 19 (n = 106) from its lengths and diameters at days 0, 2 and 5 and its treatment.
- **Task 3: next stage.** Predict the next BBCH stage from the same features as Task 1 plus the current stage; n = 62.

**Validation.** Leave-One-Group-Out over the nine Treatment × Replication groups. Hyperparameters were fixed in advance, not tuned on test folds. Stacking models used group-aware out-of-fold base predictions inside each training fold. Metrics: mean absolute error (MAE, mm), RMSE and R² for regression; accuracy and macro-F1 for classification. For every model we report a 95% interval from 4,000 bootstrap resamples of groups applied to group-level MAE, and the paired difference against a reference model; a model "beats" the reference only if its whole difference interval lies below zero.

**Baselines.** Persistence (next = current), mean growth curve by day (training groups), curve-ratio scaling (current length × ratio of the training-group mean lengths at the next and current day), population mean (Task 2), and stage-by-day lookup (Task 3).

**Models.** Linear, Ridge, Lasso, ElasticNet, k-nearest neighbours, support vector regression, Gaussian process, Random Forest, Extra Trees, Gradient Boosting, XGBoost and a two-layer MLP; a residual hybrid (curve-ratio baseline plus an XGBoost model on its residual) for Task 1; stacking (Random Forest, XGBoost, SVR and a Gaussian process, with a Ridge meta-learner) and soft voting (Random Forest, Extra Trees, XGBoost). Classifiers: logistic regression, KNN, SVC, Random Forest, Extra Trees, Gradient Boosting, XGBoost, an MLP, and soft voting and stacking over Random Forest, XGBoost and logistic regression. **[†: the Random Forest and Ridge residual hybrids for Task 1, and the linear + GP/RF residual hybrids and the Ridge-meta stacking for Task 2, are not in the released build.]** Deep sequence models were not trained, because nine groups and 62 samples cannot support them.

### 3.4 Lighting simulation

The simulation asks which lighting decisions a flowering forecast can improve. It is an **in-silico study**: bud timing comes from the phenology data and night temperature from observed site weather; the lighting response itself is assumed from the literature. It does not predict real energy savings.

**Plant cycle.** Each virtual plot cycles through four states.

1. *Ready:* the plot needs a number of lit nights with night temperature at or above the gate to induce a bud. The number is drawn from a normal distribution (mean 32, SD 4, minimum 5), in line with the 28 to 35 days to 50% flowering under night-breaking reported by Jiang [6] **[VERIFY in the full text]**.
2. *Bud:* after emergence, anthesis occurs after A days. A is 19 with probability 0.374 (the share of day-19 buds at stage 519 in the data) and otherwise 20 or 21 with equal probability. The resulting mean is about 20 days and the SD about 0.9 days. This interval is consistent with the 21–26 day floral stage reported by Tran et al. [9], and sits at the lower end of the 20–25 days from bud appearance to full bloom reported for light-induced winter flowering of *H. polyrhizus* in Hainan [10], where cooler winter temperatures would be expected to lengthen it. It also lies between the 15 and 23 days from floral bud formation to bloom reported for red-fleshed pitaya at 40/30 °C and 30/20 °C [22].
3. *Rest:* a recovery period drawn uniformly from 25 to 45 nights **[assumption]**.
4. The plot then returns to *Ready*. A completed anthesis is counted as one flowering cycle.

Each orchard has 200 plots. Plots start resting, with the remainder of their first rest drawn uniformly from 0 to 90 nights, about one mean cycle (32 induction + 20 bud + 35 rest nights), so that the orchard starts with its phases spread across the whole cycle.

**Steady-state accounting.** Each run lasts 3,000 nights. The first 300 are a warm-up that is simulated but not counted; lamp-nights, wasted nights and completed flowering cycles are counted only in the remaining 2,700-night window. Plant parameters are drawn from one random stream per quantity, so a plot's parameters for a given cycle do not depend on the run length. This accounting replaced an earlier 300-night accounting, which is too short (about three cycles per plot): all plots began their first rest together, and plots still in induction or budding when the run ended had used lamp-nights without a counted cycle. That inflated every lamp-nights-per-cycle figure by up to 10 lamp-nights, and distorted the value-of-information results (Supplementary note S1). With the steady-state design, every policy's lamp-nights per cycle and the total EVPI agreed to within 0.1 lamp-nights between 1,200-, 2,700- and 5,400-night windows. Cycles per plot are reported per 2,700 measured nights; continuous lighting completes 30.7, or 3.4 per 300 nights.

**Weather.** Night temperature is the observed daily minimum air temperature (T2M_MIN) at the study site, from the NASA POWER daily product (MERRA-2) at 0.28° S, 76.89° W, for 1 January 2023 to 21 December 2024 (721 days, no missing values) [23]. Each simulated orchard begins at a random day in this series and wraps around it. Over the two years the night minimum averaged 21.82 °C (SD 1.23, range 17.30 to 25.07) with a lag-1 autocorrelation of 0.70; daily maxima (T2M_MAX) averaged 28.77 °C (range 23.60 to 35.57) and all-sky shortwave irradiance 15.38 MJ m⁻² d⁻¹. The lighting controller sees a one-night-ahead forecast with 1 °C Gaussian error.

**Temperature gate.** Induction progresses only on nights that are lit and whose minimum is at or above 18 °C. This night gate is the primary model throughout. It is a simplification of the source, which states the requirement as a sustained day/night chamber regime: buds did not emerge at 27/17 °C, 29/19 °C is the minimum, and 32/22 °C is optimal [7]. The 18 °C value lies between the night halves of the blocking and minimum regimes and is not itself a reported threshold. A field study of light-induced winter flowering in *H. polyrhizus* reports a lower value, flowering when the minimum air temperature is at least 15 °C [10]. We therefore also ran the policy comparison across a night-gate band from 15 °C to 19 °C in 1 °C steps. Section 4.4 repeats the policy comparison with the full day/night pair as a sensitivity analysis; Section 3.5 gives its design and the reasons it is not the primary model.

**Site-temperature counterfactual.** We repeated the comparison with the entire observed series shifted downwards by 1 to 6 °C, holding every other assumption fixed. This asks at what night climate a night-temperature gate would begin to pay for itself. Shifts of 5 °C or more are reported but not interpreted, because under them fewer than one flowering cycle per plot per 300 nights completes and lamp-nights per cycle becomes unstable.

**Lamps.** Each plot has one lamp (15 W for 5 h, 0.075 kWh per lit night) **[assumption from the literature; VERIFY: Wang et al. [24] report 15 W LEDs, with 4 h in one table and 5 h in the text]**.

**Policies.**

| Policy | Rule |
| --- | --- |
| Fixed, every night | Lamps on every night. |
| Fixed, 40 on / 20 off | Lamps on for 40 nights, off for 20, repeating. |
| Rule-based | Stop lamps one night after bud emergence is observed. Restart after a constant 20-day anthesis plus a constant 35-day rest. No temperature gate. |
| Adaptive, no forecast | As rule-based, plus lamps are off on nights when the forecast night temperature is below the gate. |
| Adaptive, forecast-driven | As adaptive without forecast, but the restart time uses a per-plot anthesis forecast, the true anthesis day plus Gaussian error with SD σ days. |
| Oracle | Knows the true state and temperature, and lights only the nights that induce a bud. |

Bud emergence is observed with a lag of one night.

**Forecast error.** We varied σ over 0, 0.5, 1, 2, 3, 5, 7.5 and 10 days. To place the real forecast on this axis, we divided the length forecast errors of Section 4.2 by the local growth rate: 6.65 mm at day 14 (about 25 mm per day) and about 21 mm at day 19 (about 35 to 40 mm per day) correspond to roughly 0.3 and 0.6 days. This is an approximation, since stage timing is not set by length alone.

**Outcomes.** Lamp-nights per completed flowering cycle (main outcome), cycles per plot, the share of lamp-nights that produced no induction progress (wasted), and energy per cycle (kWh). All policies in a seed share the same temperatures and the same plant parameters (common random numbers).

**Replication.** Each configuration was run with 30 seeds, each one orchard of 200 plots starting at a random day of the weather record; intervals are 95% t-intervals across seeds and describe simulation variability only, not real-world uncertainty. Every orchard draws from the same two-year weather record, and a 3,000-night run passes through it about four times, so these intervals do not cover year-to-year climate variability. **[†: the one-at-a-time sensitivity analysis of the earlier draft (induction nights, mean temperature, gate, rest, temperature SD, constant anthesis guess; 8 seeds each) is not in the released build. Re-run it or remove it.]**

### 3.5 Sensitivity analysis: day/night gate

In the sensitivity runs a night counts toward induction only if its minimum reaches the night value *and* the same calendar day's maximum (T2M_MAX) reaches the day value, for the 29/19 °C minimum and the 27/17 °C blocking regime. The adaptive controllers gate on a forecast of both temperatures, each with 1 °C Gaussian error. Everything else is unchanged, and the runs are also repeated with day and night temperatures shifted together by −2 to +3 °C.

We keep the night gate as the primary model for three reasons.

1. **The source tested a sustained regime, not a per-night rule.** Chu and Chang [7] held plants at constant day/night temperatures for nine weeks. Applying their threshold to each individual day's maximum turns a statement about a sustained thermal environment into a daily switch that the experiment did not test.
2. **The day threshold sits on the site's own daytime mean.** The site's daily maximum averages 28.77 °C, 0.23 °C below the 29 °C threshold, so any per-day rule at 29 °C divides the record roughly in half and is extremely sensitive to small offsets. A 1 °C shift moves the share of nights passing the gate from 43% to 62% (warmer) or 25% (cooler) (Section 4.4). A conclusion that depends on this knife-edge would be fragile whichever way it pointed.
3. **The per-night day/night model is implausible for this orchard.** Under the 29/19 °C pair the simulated orchard completes about 40% fewer flowering cycles than under the night gate (18.0 against 30.7 cycles per plot per 2,700 nights with continuous lighting). The study orchard flowered in all nine treatment-by-replication plots; the dataset does not record how often, so this is a plausibility argument rather than a test.

### 3.6 Value of information

To find which piece of information could close the gap between the adaptive controller and the oracle, we computed the expected value of perfect information (EVPI). The controller is uncertain about five quantities: the anthesis delay A, the induction requirement R (lit nights needed), the rest length REST, the night temperature W (forecast with 1 °C error), and the plot's current readiness to be induced. Total EVPI is the paired difference in lamp-nights per cycle between the forecast-driven adaptive controller (σ = 0.5 d) and the oracle. Each variant gives the adaptive controller perfect knowledge of one or more quantities and reports the share of total EVPI it recovers. With A or REST known, the controller schedules the restart from the true values; with W known it gates on the true temperature; with R known it may stop lighting once the induction quota is met; with readiness observed it lights every ready plot whose forecast temperature passes the gate.

This analysis uses its own implementation of the simulator (`pitaya.evpi`), with ten orchards of 200 plots per seed and 30 seeds, the same plant, weather, policy and steady-state accounting assumptions as Section 3.4, and the night gate. Its random streams differ from the main simulator's, so its adaptive and oracle values (35.01 and 32.49 lamp-nights per cycle) are close to, but not identical with, Table 2. The oracle lights every ready night whose true temperature passes the gate, which maximises cycles rather than minimising lamp-nights per cycle, so a variant can in principle recover slightly more than 100% of the EVPI.

We also gave the readiness variant an imperfect observer. Each night, a ready plot is seen as ready with probability *p*<sub>detect</sub>, and a plot that is not ready (budding or resting) is wrongly seen as ready with probability *p*<sub>false</sub>. We swept *p*<sub>detect</sub> from 1.0 to 0.5 in steps of 0.1 with *p*<sub>false</sub> at 0 and 0.1, using one shared observation-noise stream so that settings are directly comparable. The expected shape of this sweep was written into the build specification before it was run.

We repeated the decomposition under the 29/19 °C day/night gate of Section 3.5. Under that gate the controllers' access to the daily maximum matters, and we ran two information structures. In the first, only the oracle and the readiness variant see the true daily maximum, and the adaptive controller gates on the night forecast alone. In the second, matching Section 4.4, the adaptive and readiness controllers see a forecast of the daily maximum with 1 °C error, exact when temperature is known, and the oracle sees the truth.

---

## 4. Results

### 4.1 Bud growth

Bud length grew close to exponentially from emergence to anthesis (Figure 1). The relative growth rate was 0.207 per day for jobo stakes (95% CI 0.199 to 0.213), 0.210 for *Erythrina* (0.201 to 0.215) and 0.202 for concrete (0.195 to 0.206), corresponding to doubling times of 3.30 to 3.43 days. The three intervals overlap, so the support system did not change the growth rate. The exponential model explained 90 to 94% of the shoot-level variance (R² 0.897 to 0.938).

The Gompertz model fitted slightly better (R² 0.957 to 0.959), but its asymptote A reached the upper bound of the search range (2,000 mm) for all three treatments. Buds therefore have not begun to saturate by anthesis at day 21, and the asymptote is not identifiable from this observation window. We report the exponential rate as the primary growth parameter for this reason.

### 4.2 Bud forecasting

**Group-level next length (Task 1, n = 62; MAE in mm).** The growth-curve baselines already do as well as any machine-learning model. No paired interval against curve-ratio scaling in this pre-specified set lies entirely below zero (a post-hoc hybrid outside it is discussed in Section 5.1). The Gaussian process, SVR, KNN, MLP, the penalised linear models and persistence are significantly worse.

| Model | MAE | 95% interval | Difference vs curve-ratio (95% interval) |
| --- | --- | --- | --- |
| Hybrid: curve-ratio + XGBoost residual | 2.45 | 1.90 to 2.98 | −0.31 (−0.73 to +0.10) |
| Extra Trees | 2.57 | 1.84 to 3.25 | −0.21 (−0.77 to +0.34) |
| Voting: RF, Extra Trees, XGBoost | 2.60 | 1.85 to 3.30 | −0.16 (−0.61 to +0.29) |
| Stacking: RF, XGBoost, SVR, GP | 2.70 | 2.16 to 3.17 | −0.07 (−0.42 to +0.28) |
| Hybrid: curve-ratio + RF residual † | 2.74 | 1.98 to 3.36 | −0.07 (−0.23 to +0.08) |
| **Curve-ratio (no machine learning)** | **2.82** | 2.08 to 3.37 | reference |
| Hybrid: curve-ratio + Ridge residual † | 2.86 | 2.12 to 3.46 | +0.05 (−0.03 to +0.14) |
| XGBoost | 2.93 | 2.35 to 3.55 | +0.20 (−0.32 to +0.74) |
| Gradient Boosting | 3.05 | 2.36 to 3.77 | +0.29 (−0.11 to +0.78) |
| Random Forest | 3.09 | 2.10 to 3.98 | +0.31 (−0.25 to +0.87) |
| Mean growth curve by day | 3.26 | 2.21 to 4.29 | +0.49 (−0.31 to +1.37) |
| Gaussian Process | 4.94 | 3.16 to 7.34 | +2.26 (+0.47 to +4.47) |
| SVR | 7.30 | 5.97 to 8.68 | +4.55 (+3.19 to +5.82) |
| KNN | 9.46 | 6.86 to 11.42 | +6.55 (+4.43 to +8.49) |
| MLP | 11.29 | 8.34 to 13.83 | +8.29 (+5.87 to +10.70) |
| Lasso, Ridge, ElasticNet | 14.15 to 15.49 | 12.25 to 17.18 | +11.32 to +12.53 |
| Persistence | 42.42 | 40.54 to 44.78 | +39.96 (+37.57 to +42.29) |

Linear models fail because growth is roughly exponential over days 0 to 21. Persistence, the baseline of the original mid-review, is a weak reference: buds roughly double in length between samples.

**Early forecasting of individual buds (Task 2; MAE in mm; "beats mean" means the paired 95% interval against the population mean lies below zero).**

| Model | Day 14 (n = 138) | Beats mean | Day 19 (n = 106) | Beats mean |
| --- | --- | --- | --- | --- |
| Linear on early lengths | 6.65 | yes | 22.55 | yes |
| Hybrid: linear + GP residual † | 6.67 | yes | 21.73 | yes |
| Hybrid: linear + RF residual † | 6.86 | yes | 21.06 | yes |
| Gaussian Process | 6.95 | yes | 21.64 | yes |
| Ridge | 6.85 | yes | 23.75 | no |
| Stacking: RF, XGBoost, SVR, Ridge † | 6.91 | yes | 21.82 | no |
| Extra Trees | 7.03 | yes | 20.85 | no |
| Voting: RF, Extra Trees, XGBoost | 7.04 | yes | 20.92 | no |
| Random Forest | 7.14 | yes | 21.50 | no |
| XGBoost | 7.36 | yes | 21.07 | no |
| SVR | 8.10 | yes | 22.55 | yes |
| MLP | 8.27 | no | 28.74 | no |
| Population mean | 9.17 | reference | 25.22 | reference |

Early size explains about 37% of the variance in day-14 length (R² 0.37 for the linear model) and at most about 20% at day 19 (R² ≤ 0.21). At day 19 only three models beat the population mean (Gaussian process, linear on early lengths, SVR). Extra Trees has the lowest day-19 MAE, but its interval against the mean (−6.89 to +0.89) includes zero, and the ranking at day 19 is not reliable at n = 106.

**Next stage (Task 3, n = 62).** Six models (SVC, Extra Trees, Random Forest, XGBoost, stacking, soft voting) and a plain lookup of stage by day all reach 98.39% accuracy (61 of 62 correct; macro-F1 97.50%). The single error sits at day 19, where stages 518 and 519 overlap. MLP reaches 96.77%, KNN, logistic regression and Gradient Boosting 95.16%, and persistence 20.97%. One sample moves accuracy by 1.6 points, so differences among these models are not meaningful.

**Support system.** Consistent with the overlapping growth-rate intervals above, bud length did not differ detectably between support systems (replicate-mean ANOVA, n = 3 per treatment): day 7, p = 0.62; day 12, p = 0.22; day 16, p = 0.57; day 19, p = 0.74. Treatment means at day 19 were 282.3, 277.1 and 278.8 mm for jobo, *Erythrina* and concrete stakes **[†]**. With three replicates the test has low power, so this is absence of evidence, not evidence of absence.

### 4.3 Lighting simulation

**The temperature gate is almost inactive at this site.** Over 2023–24 the night minimum fell below the 18 °C gate on only 2 of 721 nights (0.3%), and never below 17 °C (Figure 5a). A night-gated controller therefore has almost nothing to switch off.

**Table 2.** Policies under observed site weather, steady state (mean and 95% interval across 30 seeds; cycles per plot per 2,700 measured nights).

| Policy | Lamp-nights per cycle | Cycles per plot | Wasted lamp-nights | kWh per cycle |
| --- | --- | --- | --- | --- |
| Fixed, every night | 88.0 (87.95 to 88.04) | 30.7 | 63.1% | 6.60 |
| Fixed, 40 on / 20 off | 68.4 (68.38 to 68.50) | 26.3 | 52.6% | 5.13 |
| Rule-based | 35.30 (35.27 to 35.33) | 29.9 | 8.0% | 2.65 |
| Adaptive, no forecast | 35.24 (35.20 to 35.27) | 29.8 | 7.8% | 2.64 |
| Adaptive, forecast-driven (σ = 0.5 d) | 35.03 (34.99 to 35.07) | 29.8 | 7.3% | 2.63 |
| Oracle | 32.48 (32.45 to 32.51) | 30.7 | 0.0% | 2.44 |

Adaptive lighting used **60.2%** fewer lamp-nights per cycle than lighting every night and **48.8%** fewer than the 40-on, 20-off schedule, but only **0.8%** fewer than the rule-based policy. It used 7.9% more than the oracle.

**Almost all of the saving comes from one rule: switch the lamps off when a bud appears.** The rule-based policy, which has neither a forecast nor a temperature gate, already reaches 35.3 lamp-nights per cycle against the oracle's 32.5, closing 94.9% of the gap between continuous lighting and the oracle. Adding the gate and a forecast recovers only 0.27 of the remaining 2.82 nights.

The rule's fixed 35-night rest guess has a small flowering cost that only a long run shows: rule-based completes 2.5% fewer cycles than continuous lighting or the oracle (29.9 against 30.7 per plot), because plots whose real rest is shorter than 35 nights wait for the lamps. The adaptive controllers lose the same plus 0.3% to the gate.

**The result does not depend on where in the 15–19 °C band the night gate sits.** At every gate in the band the rule-based policy closes 94.5 to 95.1% of the gap between continuous lighting and the oracle (`simulation_gate_band_summary_steady.csv`). The forecast-driven controller's saving over rule-based ranges from 0.6% at 15 °C to 1.5% at 19 °C. At 15 to 17 °C no observed night falls below the gate, so the gate does nothing and the remaining 0.6% is entirely the rounding effect described below. The lower bound of the band therefore makes the gate even less relevant at this site; it does not change the role of the state-triggered rule. Because 15 °C is a night threshold, it does not bear on the day/night sensitivity analysis of Section 4.4.

**Table 3.** Effect of anthesis-forecast error under observed weather (steady state, 30 seeds).

| Forecast error σ (days) | Lamp-nights per cycle | Difference vs no forecast |
| --- | --- | --- |
| 0 | 35.28 | +0.04 |
| 0.5 | 35.03 | −0.20 |
| 1 | 35.05 | −0.18 |
| 2 | 35.13 | −0.11 |
| 3 | 35.25 | +0.01 |
| 5 | 35.63 | +0.40 |
| 7.5 | 36.30 | +1.07 |
| 10 | 37.11 | +1.88 |
| No forecast (constant 20 days) | 35.24 | reference |

Across the plausible range, from a perfect forecast to a 3-day error, lamp use varied by under 0.3 lamp-nights per cycle (35.03 to 35.28), under 1% (Figure 6b). Only deliberately degraded forecasts begin to cost: +1.1 lamp-nights at σ = 7.5 days and +1.9 (5%) at σ = 10 days. A perfect forecast was marginally *worse* than a constant 20-day guess (+0.04 nights), and moderate noise marginally better (−0.20 nights at σ = 0.5). The second effect is not forecast skill: the restart night is an integer, and positive forecast noise delays it by one night, which saves a lamp-night. Most of the 0.8% saving of the forecast-driven controller over rule-based in Table 2 reflects this rounding. The length-based forecast of Section 4.2 corresponds to roughly 0.3 to 0.6 days of timing error, well inside the flat region.

**Table 4.** Night-temperature counterfactual: the observed series shifted downwards, 18 °C night gate (steady state, 30 seeds per setting; lamp-night saving over rule-based as a ratio of pooled means; cycles per plot per 2,700 nights).

| Temperature shift (°C) | Mean night minimum (°C) | Nights below gate | Saving, forecast-driven | Saving, no forecast | Cycles per plot, rule-based → no forecast |
| --- | --- | --- | --- | --- | --- |
| 0 (study site) | 21.8 | 0.3% | 0.8% | 0.2% | 29.9 → 29.8 (−0.3%) |
| −1 | 20.8 | 1.0% | 1.5% | 1.0% | 29.8 → 29.5 (−1.2%) |
| −2 | 19.8 | 7.1% | 5.4% | 5.0% | 29.1 → 28.0 (−3.9%) |
| −3 | 18.8 | 25.7% | 20.6% | 20.4% | 25.8 → 23.3 (−9.9%) |
| −4 | 17.8 | 53.7% | 48.2% | 48.1% | 18.9 → 16.7 (−11.8%) |
| −5, −6 | 16.8, 15.8 | 81.9%, 96.6% | not interpretable | not interpretable | 10.4 → 7.6; 2.2 → 1.2 |

The two adaptive policies converge as the site cools, because the gate, not the forecast, drives the saving.

**The cold-site saving costs flowering.** At 18.8 °C and below, the gate skips nights that the one-night forecast calls cold but that are actually warm enough. Those nights would have counted toward induction, so the gated controller completes 10 to 12% fewer cycles than rule-based. Lamp-nights per cycle hides this, so the saving must be read together with the cycle column. A temperature gate becomes worth implementing only where mean night minima fall below about 20 °C.

### 4.4 Sensitivity analysis: the day/night gate

The published requirement is a day/night pair. At the study site the night half is almost always met and the day half is not (Table 5).

**Table 5.** Share of the 721 days at the study site meeting each half of the published regimes (NASA POWER daily T2M_MIN and T2M_MAX).

| Regime | Night minimum at or above | Day maximum at or above | Both |
| --- | --- | --- | --- |
| 29/19 °C (minimum) | 99.0% (714 days) | 42.6% (307 days) | 42.6% |
| 27/17 °C (blocking) | 100% (721 days) | 80.2% (578 days) | 80.2% |

Applied as a per-night rule (Section 3.5), the day/night pair changes the size of the gate's effect considerably (Table 6).

**Table 6.** Policies at the study site under each gate setting (steady state, 30 seeds, σ = 0.5 d; mean and 95% interval; cycles per plot per 2,700 nights).

| Gate | Nights gate closed | Policy | Lamp-nights per cycle | Cycles per plot |
| --- | --- | --- | --- | --- |
| Night 18 °C (primary; Table 2) | 0.3% | Continuous | 88.0 (87.95 to 88.04) | 30.7 |
| | | Rule-based | 35.30 (35.27 to 35.33) | 29.9 |
| | | Adaptive, no forecast | 35.24 (35.20 to 35.27) | 29.8 |
| | | Adaptive, forecast-driven | 35.03 (34.99 to 35.07) | 29.8 |
| | | Oracle | 32.48 (32.45 to 32.51) | 30.7 |
| Day/night 27/17 °C | 19.6% | Continuous | 96.5 (96.38 to 96.65) | 28.0 |
| | | Rule-based | 44.01 (43.89 to 44.13) | 27.3 |
| | | Adaptive, no forecast | 36.99 (36.90 to 37.08) | 26.0 |
| | | Adaptive, forecast-driven | 36.83 (36.74 to 36.92) | 25.9 |
| | | Oracle | 32.47 (32.42 to 32.51) | 28.0 |
| Day/night 29/19 °C | 57.0% | Continuous | 149.9 (148.7 to 151.2) | 18.0 (17.9 to 18.2) |
| | | Rule-based | 98.1 (96.9 to 99.3) | 17.6 (17.5 to 17.8) |
| | | Adaptive, no forecast | 43.00 (42.52 to 43.47) | 15.1 (15.1 to 15.2) |
| | | Adaptive, forecast-driven | 42.87 (42.39 to 43.34) | 15.1 (15.0 to 15.2) |
| | | Oracle | 32.55 (32.38 to 32.71) | 18.0 (17.9 to 18.2) |

**The main conclusion holds under all three gate settings: the anthesis forecast adds nothing.** The forecast-driven controller differs from the no-forecast controller by under 1% under every gate (35.03 against 35.24 under the night gate, mostly the rounding effect of Section 4.3; 36.83 against 36.99; 42.87 against 43.00), with overlapping intervals under both day/night pairs.

What changes is the role of the gate. Under 27/17 °C the gate saves 16% of lamp-nights per cycle over rule-based and costs 5% of cycles. Under 29/19 °C it saves 56% and costs 14% of cycles (15.1 against 17.6), and the state-triggered rule no longer captures most of the saving: it closes 44% of the gap between continuous lighting and the oracle, against 95% under the night gate and 82% under 27/17 °C. The secondary claim that one rule captures most of the achievable saving therefore holds under the primary gate and the blocking regime, but not under the per-night 29/19 °C rule.

The 29/19 °C results are knife-edge. With day and night temperatures shifted 1 °C warmer, the gate is closed on 38% of nights and continuous lighting completes 23.8 cycles per plot; 1 °C cooler, it is closed on 75% and completes 11.5; 2 °C cooler, fewer than one cycle per plot per 300 nights completes (`simulation_day_gate_summary_steady.csv`). Because both halves of each pair move together, the 27/17 °C gate at the observed site gives exactly the result of the 29/19 °C gate at a site 2 °C warmer.

Night lighting cannot remedy a daytime limit: it extends the photoperiod but does not raise the daytime temperature. If daytime warmth did limit emergence at a site, the decision it would inform is whether to light at all during cool spells, which calls for a temperature forecast rather than a flowering forecast.

### 4.5 Value of information: where the remaining headroom lies

The adaptive controller of Section 3.6 uses 35.01 lamp-nights per cycle and the oracle 32.49. Total EVPI is therefore 2.53 lamp-nights per cycle (95% CI 2.52 to 2.54), 7.2% of current use (Table 7).

**Table 7.** Expected value of perfect information under the night gate, by quantity known (steady state; 30 seeds × 10 orchards × 200 plots; gain = reduction in lamp-nights per cycle against the adaptive controller, paired by seed; cycles per plot per 2,700 nights).

| Controller knows | Lamp-nights per cycle | Gain (95% CI) | Share of EVPI | Cycles per plot |
| --- | --- | --- | --- | --- |
| Anthesis delay A | 35.26 | −0.25 (−0.25 to −0.24) | −10% | 29.8 |
| **Rest length REST** | **32.72** | **+2.29 (+2.29 to +2.30)** | **91%** | 30.5 |
| Night temperature W | 35.00 | +0.02 (+0.01 to +0.03) | 1% | 29.8 |
| Induction requirement R | 35.02 | 0.00 | 0% | 29.7 |
| All plant parameters (A, R, REST) | 32.53 | +2.49 (+2.48 to +2.50) | 98.5% | 30.6 |
| All plant parameters and temperature | 32.49 | +2.53 (+2.52 to +2.54) | 100% | 30.7 |
| **Plot readiness (observed)** | **32.53** | **+2.49 (+2.48 to +2.50)** | **98.5%** | 30.6 |
| Readiness and temperature (= oracle) | 32.49 | +2.53 (+2.52 to +2.54) | 100% | 30.7 |

**Knowing when a plot is ready again is what pays, and the rest length is how to know it.** Observing readiness recovers 98.5% of the headroom. Knowing each plot's anthesis delay and rest length recovers exactly the same, to the last decimal, because the controller already sees emergence: emergence plus the anthesis delay plus the rest length *is* the night the plot becomes ready again, so the two variants light the same nights. The rest length alone recovers 91%. Its uncertainty, uniform over 25 to 45 nights against the controller's constant 35, is the controller's main remaining error: it restarts the lamps too early for plots with a long rest and too late for plots with a short one.

Three quantities are worth nothing. Knowing the induction requirement R gains exactly zero, because the controller already learns that induction is complete when the bud emerges, one night later. Knowing A exactly *loses* 0.25 lamp-nights per cycle, because the reference controller's noisy anthesis forecast benefits from the integer-rounding effect of Section 4.3, which exact knowledge removes. Knowing the night temperature exactly gains 0.02, because at this site almost every night passes the gate.

**A readiness signal must be specific; it need not be sensitive (Table 7c).** With no false positives, missing up to half of the ready nights leaves the lamp-night saving essentially intact (94 to 100% of the EVPI): every lit night still falls on a ready plot. The cost is in flowering, since induction stretches out, and cycles per plot fall by 27% at a 50% detection rate. False positives are the opposite. A plot spends about 56 nights per cycle budding or resting, and lighting 10% of them wastes about 5.5 lamp-nights per cycle, more than twice the whole EVPI. At *p*<sub>false</sub> = 0.1 the readiness controller does worse than the adaptive controller at every detection rate (−117 to −124% of the EVPI). Scaling that cost linearly, a readiness signal breaks even only below a false-positive rate of roughly 4–5% per night; this break-even value is an extrapolation, not a simulated result.

**Table 7c.** Readiness observed with error, night gate (steady state, 30 seeds; share of the EVPI of Table 7; cycles per plot per 2,700 nights in brackets).

| *p*<sub>detect</sub> | *p*<sub>false</sub> = 0 | *p*<sub>false</sub> = 0.1 |
| --- | --- | --- |
| 1.0 | 98.5% (30.6) | −118.9% (30.6) |
| 0.9 | 98.2% (29.4) | −119.2% (29.4) |
| 0.8 | 98.8% (28.0) | −118.7% (28.0) |
| 0.7 | 100.3% (26.4) | −117.2% (26.4) |
| 0.6 | 100.4% (24.5) | −116.9% (24.5) |
| 0.5 | 93.8% (22.3) | −123.7% (22.3) |

**Under the day/night gate the decomposition depends on who sees the daily maximum (Table 7d).** Knowing the anthesis delay and the induction requirement is worth nothing under both information structures, as under the night gate. What fills the headroom differs.

**Table 7d.** EVPI under the 29/19 °C day/night gate (steady state; 30 seeds × 10 orchards × 200 plots).

| Information structure | Adaptive | Oracle | Total EVPI (% of use) | Plot readiness | Plant parameters (A, R, REST) | Exact temperature |
| --- | --- | --- | --- | --- | --- | --- |
| Only the oracle and readiness variant see the true daily maximum | 96.7 | 32.6 | 64.1 (66.3%) | 100.0% | 5.9% | −1.5% |
| Controllers see a 1 °C forecast of the daily maximum (as in Table 6) | 42.8 | 32.6 | 10.3 (24.0%) | 8.5% | 8.5% | 88.3% |

In the first structure readiness again recovers essentially all of the EVPI, but that variant is also the only non-oracle controller that knows the daily maximum, and the adaptive baseline, blind to the day half of the gate, lights almost as much as rule-based. Most of its 64 lamp-nights of EVPI is therefore the value of knowing the day temperature, delivered together with readiness. In the second structure, where the baseline and the readiness variant see the same day forecast, the EVPI falls to 10.3 lamp-nights per cycle, exact temperature recovers 88% of it, and readiness only 8.5%, again exactly what the plant parameters recover. Because the daily maximum sits on the 29 °C threshold, a 1 °C forecast error misclassifies many days, and temperature information becomes the most valuable quantity.

Two parts of the decomposition hold under every gate and information structure: the anthesis delay and the induction requirement are worth nothing, and, wherever the readiness variant and the plant-parameter variant see the same temperature information, they recover exactly the same share. Which quantity fills the rest depends on the gate. Under the primary night gate it is the timing of readiness, in practice the rest length. Under a per-night day/night gate, with day forecasts as uncertain as night forecasts, it is temperature.

The information that pays under the primary gate is therefore when each plant comes back into an inducible state after flowering, not when its bud will open. This is the same conclusion as Section 4.3 reached from the other direction: a forecast of anthesis acts on the bud phase, where there is almost no uncertainty left, while the restart decision acts on the end of the rest phase, where the uncertainty is.

### 4.6 Two ablations: does complexity or history help?

**Developmental history does not improve the forecast.** We compared models given only the latest observation against the same models given the observed trajectory, under identical leave-one-group-out validation (Table 8). History never helped, and in both cases re-run by the released build it measurably hurt.

**Table 8.** Latest observation versus developmental history (mean of per-group MAE, mm; a negative difference would mean history helps).

| Task | Model | Latest only | With history | Difference (95% CI) |
| --- | --- | --- | --- | --- |
| Next length (n = 62) | Random Forest | 2.70 | 2.95 | +0.25 (+0.03 to +0.55) |
| Next length (n = 62) | Linear † | 13.96 | 14.01 | +0.04 (−0.57 to +0.80) |
| Bud day-14 length (n = 138) | Random Forest † | 6.56 | 6.76 | +0.20 (−0.26 to +0.64) |
| Bud day-14 length (n = 138) | Linear | 6.29 | 6.89 | +0.60 (+0.17 to +1.14) |

This answers a natural hypothesis in the negative: at this sample size the extra lag features add variance without adding signal, because current bud size already encodes the trajectory that produced it. Random Forest on the latest observation alone (2.70 mm) does better than the same model with history and better than the full-feature Random Forest of Section 4.2 (3.09 mm).

**The inflated accuracy is structural, not a splitting artifact.** A common explanation for implausibly high phenology-model scores is validation that lets correlated records fall on both sides of the split. That is not what happens here (Table 9). Grouped leave-one-group-out and a naive random 9-fold split give similar answers, and for stage classification they are identical.

**Table 9.** Random 9-fold versus grouped leave-one-group-out, Random Forest (pooled MAE).

| Task | Random 9-fold | Grouped LOGO | Ratio |
| --- | --- | --- | --- |
| Next length (n = 62), MAE mm | 3.55 | 2.96 | 1.20 |
| Bud day-14 length (n = 138), MAE mm | 7.25 | 7.14 | 1.02 |
| Next stage (n = 62), accuracy | 98.39% | 98.39% | 1.00 |

The 98.39% stage accuracy therefore does not come from an optimistic split. It comes from the design of the data: each sampling day corresponds to one BBCH stage, so stage is recoverable from the calendar alone. Grouped validation is still the correct choice, and we use it throughout, but reporting it is not sufficient protection against this kind of result. The protection is a baseline that uses the suspect shortcut directly.

---

## 5. Discussion

### 5.1 Nothing complex helped, and that is the result

Five separate comparisons in this study pit a more elaborate option against a simpler one, and the simpler option wins or ties every time. About thirty model configurations, including residual hybrids and stacked ensembles, are statistically indistinguishable from curve-ratio scaling for next-length prediction, and none in the pre-specified set beats it. Six classifiers tie a lookup table. Adding developmental history to the feature set never helped and measurably hurt. The Gompertz model fits marginally better than an exponential but at the cost of a parameter the data cannot identify. A forecast-driven controller is indistinguishable from the same controller using a constant.

The common cause is that the underlying process is simple and the sample is small. Bud length follows a near-exponential trajectory with a relative growth rate that varies little between groups, and anthesis follows emergence after 19 to 21 days. A parametric curve captures almost all of the available structure, leaving flexible models to fit noise across nine groups. This is not an argument against machine learning in phenology. It is an argument for reporting the baseline that the structure of the data implies, so that the margin attributable to the model is visible.

The qualifier "pre-specified" matters, and one model shows why. The model set was fixed before the benchmark ran. During development, outside that set, a curve-ratio baseline with an Extra Trees model on its residual did clear the threshold: its paired 95% interval against curve-ratio scaling was −0.29 to −0.01 mm, which excludes zero. We do not report it as a better model. An interval whose upper bound is −0.01, found by trying configurations until one crossed the line on nine groups, is what a multiple-comparisons problem looks like: with enough residual learners, feature sets and hyperparameters, one of them will exclude zero by a hair through chance alone, and the next nine groups would be unlikely to repeat it. This is the paper's own argument in miniature. A margin over a strong baseline is only evidence if the comparison was fixed in advance. Searched-for margins that barely clear a threshold mostly measure the search. The hybrid is not part of the released build.

### 5.2 High accuracy from measurement design, not from skill

Our next-stage accuracy of 98.4% would, reported alone, suggest a solved problem. It is produced by a lookup of BBCH stage against sampling day, because the study design assigned one stage to each sampling occasion. Any model with access to the date recovers the mapping.

The instructive part is the diagnosis. The usual explanation for such results is validation leakage, and the usual remedy is grouped splitting. Here, grouped leave-one-group-out and a naive random split return the same 98.39% (Table 9). The shortcut is not in the split; it is in the features, inherited from a sampling protocol in which stage and date are confounded. Grouped validation was still the right choice and we use it throughout, but it would not have revealed this. What revealed it was running a baseline that exploits the suspected shortcut directly. We suggest this as general practice for phenology datasets with scheduled observation days: before reporting a classifier, report what the calendar alone achieves.

A corollary for dataset design: if the goal is a model that predicts developmental stage from plant measurements, observation days must be decoupled from expected stage, for example by staggering plants or sampling at irregular individual intervals.

### 5.3 Where the value of a flowering forecast actually lies

The controller decomposition gives a clear ordering. Against the oracle's 32.5 lamp-nights per cycle, continuous lighting costs 88.0 and a 40-on, 20-off schedule 68.4. A rule that switches lamps off one night after a bud is observed reaches 35.3, closing 95% of the gap between continuous lighting and the oracle (92% of the gap between the 40/20 schedule and the oracle). Adding a temperature gate and a per-plot anthesis forecast recovers 0.27 of the remaining 2.8 nights, and most of that comes from rounding of the restart night rather than from forecast skill.

The reason a forecast adds so little is structural rather than a shortcoming of our models. Once a bud is visible, the remaining time to anthesis is nearly deterministic in this dataset, 19 to 21 days with a standard deviation near 0.9 days. There is almost no uncertainty for a forecast to reduce. Our best image-free forecast corresponds to roughly 0.3 to 0.6 days of timing error, and forecasts with up to 3 days of error change lamp use by under 1%; only a deliberately degraded forecast with a 10-day standard deviation costs 5%. The EVPI decomposition confirms it: perfect knowledge of the anthesis delay is worth nothing to the controller (Table 7).

This does not mean prediction is useless for pitaya lighting. It locates where prediction would pay: before any bud is visible, at the moment a plant becomes ready to be induced again after flowering. Observing that moment recovers 98.5% of the remaining headroom of 2.5 lamp-nights per cycle, and knowing each plant's rest length recovers 91% on its own (Table 7). Under this controller the two are the same information: once emergence is observed, the anthesis delay and the rest length fix the night the plant is ready, which is why the readiness and plant-parameter variants recover identical shares. The induction requirement, by contrast, is worth nothing, because emergence reveals it one night later. The practical question is therefore not "how will this plant behave?" in general but "when will this plant's rest end?", and a readiness signal is the direct way to answer it. Such a signal must be specific more than sensitive: missing half of the ready nights costs flowering but almost no lamp-nights, whereas lighting 10% of not-ready nights wastes more than the whole headroom (Table 7c). That ordering is specific to the night gate. Under the per-night day/night sensitivity gate, with realistic day forecasts, temperature information is worth more than readiness (Table 7d); the finding that holds under every specification is that the anthesis delay and the induction requirement are worth nothing. A model, or a sensor, that told the grower which plots are ready would act on real uncertainty. Whether such a signal exists is open: the only transcriptomic comparison of lit, not-yet-flowering pitaya with unlit plants found 139 differentially expressed genes, a faint signature next to the 12,352 at the bud stage [10]. Building one requires data that does not currently exist in public form: plant-level records pairing lighting history with flowering outcome. We regard the construction of such a dataset as the main prerequisite for predictive lighting control in this crop, and the clearest implication of this study.

### 5.4 Temperature limits are a property of the site

At the study site the night gate contributed 0.8% (0.2% without a forecast). Shifting the observed series downward shows its benefit rising to 5% at 19.8 °C, 21% at 18.8 °C and 48% at 17.8 °C mean night minimum (Table 4), but at the cost of 10 to 12% fewer flowering cycles at the colder settings. A night gate is worth implementing only where nights are cool, which is consistent with the geography of the supplemental-lighting literature: Taiwan, Vietnam, Hainan and southern China, rather than the equatorial lowlands [2, 5, 9, 11].

The published requirement is a sustained day/night regime [7], and at this site the day half, not the night half, is the one close to its limit. Applied as a per-night rule, the day/night pair changes how much the gate saves and how much flowering it costs (Table 6), but the 29 °C threshold sits on the site's own mean daily maximum, so those numbers swing widely with a 1 °C offset, and under 29/19 °C they imply about 40% less flowering than the night-gate model at an orchard that flowered in every plot. What does not change under any gate setting is that the anthesis forecast adds nothing. Controller components should be specified per site climate, papers proposing adaptive lighting should state the day and night temperature regime for which their logic was designed, and field temperature logs from lit orchards are needed before a daytime limit can be built into a controller.

### 5.5 Support system

Bud growth rate did not differ detectably between jobo live stakes, *Erythrina* live stakes and concrete stakes, by overlapping bootstrap intervals on the relative growth rate and by replicate-level ANOVA at four sampling days. With three replicates per treatment the power to detect small effects is low, so this is absence of evidence rather than evidence of absence. It does mean that, for forecasting purposes, a single growth model serves all three systems.

---

## 6. Limitations

1. **The lighting study is a simulation.** No light, flowering response or energy was measured. Induction length, the temperature gate, the rest period and lamp power are taken from the literature or assumed, and several remain unverified against their original sources. All lighting results are relative differences under stated assumptions, not predicted field savings.
2. **The temperature gate simplifies its source.** The published requirement is a sustained day/night regime tested for nine weeks under constant chamber temperatures and applied to bud emergence [7]. The primary model gates induction on night minima at 18 °C, with a 15–19 °C band as a sensitivity analysis; the 15 °C lower bound is a field observation in a different species [10]. The day/night sensitivity analysis (Section 4.4) applies the full pair, but per night and to a field daily maximum, which the source did not test. Neither form is validated in the field. The thresholds are taken from the abstract; the full text should be read for the treatment details and stage definitions.
3. **Weather cannot be joined to bud records.** The phenology dataset records days since bud emergence, not calendar dates, so no bud observation can be matched to the weather on the day it was made, even at the same site. Weather enters only as the simulator's forcing. No weather variable is used as a predictor anywhere in this paper, and this weather must never be paired with bud observations from any other location. For the same reason we cannot test whether emergence at the site clustered in warm spells, or how often plots flowered.
4. **One site, one dataset, nine groups, three replicates.** All results are conditional on a single orchard in the Ecuadorian Amazon and a single reproductive-phase protocol. Generalisation to other cultivars, climates or management is untested.
5. **Simulation intervals understate real uncertainty.** Confidence intervals across seeds describe simulation variability only. Every orchard draws from the same two-year weather record, and each 3,000-night run passes through it about four times, so year-to-year climate variability is not represented.
6. **Steady-state accounting is a modelling choice.** The steady-state figures describe a long-run orchard in which plants are spread across the flowering cycle. A grower lighting a synchronised block for one season would see figures closer to the 300-night accounting of Supplementary note S1. The steady-state design (warm-up, window length, initial phase spread) was finalised after a convergence check failed with the first version, which used warm-up alone.
7. **The EVPI analysis uses its own simulator implementation.** Its assumptions match Section 3.4, but its random streams differ, so its adaptive and oracle values differ slightly from Table 2. Its perfect-readiness variant assumes readiness can be observed without error; Table 7c relaxes this, but no current sensor is known to provide the required specificity.
8. **Bud identity is unreliable beyond the early days.** Day 7 could not be used as a forecasting input because it was recorded on mostly different buds than days 0 to 5, which limits the available horizons and sample sizes.
9. **Degenerate counterfactual settings.** At shifts of 5 °C or more, fewer than one flowering cycle per plot per 300 nights completes and lamp-nights per cycle is unstable; those rows are reported but not interpreted.
10. **No image or cultivar modality.** The dataset contains no images, cultivar identity, plant-level light measurement or molecular data, so no multimodal claim is made.

---

## 7. Conclusion

On an open pitaya phenology dataset, no machine-learning model, hybrid or ensemble in the pre-specified set outperformed a growth-curve baseline, and a widely reportable 98.4% stage accuracy was reproduced by a lookup of stage against sampling day, a shortcut that grouped validation does not expose. Embedding realistic and degraded forecasts in a simulated lighting controller driven by observed site weather, we found that lamp use per flowering cycle is insensitive to anthesis-forecast error across the entire plausible range, and that, under the primary night-gate specification, nearly all of the achievable saving comes from a single state-triggered rule. The remaining headroom is recovered by knowing when each plant becomes ready to be induced again, which under this controller is the same as knowing its post-flowering rest length; the anthesis delay and the induction requirement are worth nothing, and a readiness signal is useful only if its false-positive rate is very low. A temperature gate matters only at sites with cool nights; a sensitivity analysis with the published day/night requirement changes the gate's effect but not the conclusion that the anthesis forecast adds nothing. The value of prediction for lighting control therefore lies before the bud is visible, in the timing of readiness, rather than in the bud phase, and realising it requires plant-level datasets pairing lighting history with flowering outcome, which do not yet exist in public form.

---

## Supplementary note S1: 300-night accounting

The build specification's acceptance values, and earlier drafts of this paper, counted lamp-nights and completed cycles over a single 300-night run in which every plot began its first rest together. That run holds only about three cycles per plot, and plots still in induction or budding at night 300 carry lamp-nights without a counted cycle. The table compares the two accountings (30 seeds each; 300-night values from `simulation_policies.csv` and `evpi_*.csv`, steady-state values from the `*_steady.csv` files).

| Quantity | 300 nights | Steady state |
| --- | --- | --- |
| Lamp-nights per cycle: continuous / rule-based / adaptive / oracle | 99.6 / 45.3 / 44.5 / 38.1 | 88.0 / 35.3 / 35.0 / 32.5 |
| Rule-based share of the continuous-to-oracle gap | 88% | 95% |
| Adaptive saving over rule-based | 1.7% | 0.8% |
| Adaptive above the oracle | 16.8% | 7.9% |
| Night-gate saving at 18.8 / 17.8 °C (counterfactual) | 18.7% / 46.7% | 20.6% / 48.2% |
| Total EVPI (lamp-nights per cycle) | 6.51 | 2.53 |
| Perfect readiness, share of EVPI | 101.8% | 98.5% |
| Plant parameters (A, R, REST), share of EVPI | 10.8% | 98.5% |
| Readiness, *p*<sub>detect</sub> = 0.8, *p*<sub>false</sub> = 0 | 160% | 98.8% |

The qualitative conclusions about the forecast and the state-triggered rule are the same under both accountings and stronger in steady state. The value-of-information conclusion is not. Over 300 nights the controller spends a large share of the run in its first cycle, before it has seen any emergence, and during that cycle only an observed readiness signal helps; knowing rest lengths cannot. That start-up period made readiness look far more valuable than the plant parameters. Over a long run the start-up is negligible, and the two are worth the same. The 300-night readiness-noise sweep was also non-monotone, with shares above 150%, because missed detections shifted which plots were mid-cycle when the run ended.

---

## Data and code availability

- **Phenology data:** Vargas, Y. *Phenological and fruit quality evaluation of red pitahaya (Hylocereus undatus)*. Mendeley Data, V1, 2025. DOI 10.17632/b5wjz4s77j.1, CC BY 4.0. **[VERIFY: authors, and that the analysed file matches the deposit]**
- **Weather data:** NASA Langley Research Center POWER Project, daily MERRA-2 and CERES SYN1deg products, point at 0.28° S, 76.89° W, 1 January 2023 to 21 December 2024. Accessed 30 November 2026.
- **Code:** the `pitaya-flowering` repository. `make all` runs `scripts/run_growth.py` (growth model and weather summary), `scripts/run_benchmark.py` (forecasting benchmark), `scripts/run_ablations.py` (history and split-scheme ablations), `scripts/run_simulation.py` (lighting simulator, policy comparison, forecast-error sweep, site counterfactual), `scripts/run_day_gate.py` (day/night gate sensitivity analysis), `scripts/run_gate_band.py` (15–19 °C night-gate band), `scripts/run_evpi.py` (value-of-information decomposition) and `scripts/make_figures.py`. The simulation scripts run with `--steady` (`make steady`) for the steady-state results reported in Sections 4.3–4.5, written to `results/*_steady.csv`; without it they reproduce the 300-night accounting of Supplementary note S1. Result tables are written as CSV to `results/`. Random seeds are fixed throughout. The support-system ANOVA is not yet in the repository. **[Deposit on GitHub or Zenodo and insert the DOI.]**

---

## References

**[Complete and format to the target venue. Verify every entry against the original source. Entries 5–9, 11–14 and 16–20 were located by semantic search; entry 10 was read in full text via Europe PMC and read at abstract level.]**

1. Wang, G., & Chen, B. (2026). Spatial distribution, planting years, and supplemental lighting adoption years of pitaya plantations on Hainan Island, China. Zenodo. DOI 10.5281/zenodo.23953009.
2. Chen, R., Ding, Y., Liu, W., et al. (2025). Physiological effects and technical strategies of LED supplemental lighting for pitaya cultivation: a review. *PeerJ*, 13, e19720.
3. En, X., Wu, H., & Jiang, F. (2026). Lightweight detection method for yellow dragon fruit flowers in low-light environments based on LLDF-YOLO11n. *Transactions of the Chinese Society of Agricultural Engineering*, 42(17), 294–302.
4. Kuijpers, W. J. P., Antunes, D. J., van Mourik, S., van Henten, E. J., & van de Molengraft, M. J. G. (2022). Weather forecast error modelling and performance analysis of automatic greenhouse climate control. *Biosystems Engineering*, 214, 207–229.
5. Jiang, Y.-L., et al. (2012). The photoperiod-regulated bud formation of red pitaya (*Hylocereus* sp.). *HortScience*.
6. Jiang, Y.-L. (2020). Seasonal response of night-breaking on floral bud formation in red pitaya (*Hylocereus* sp.) in a noninductive period. *Scientia Horticulturae*.
7. Chu, Y.-C., & Chang, J.-C. (2020). Regulation of floral bud development and emergence by ambient temperature under a long-day photoperiod in white-fleshed pitaya (*Hylocereus undatus*). *Scientia Horticulturae*, 271, 109479. https://doi.org/10.1016/j.scienta.2020.109479.
8. Jiang, Y.-L., et al. (2016). Bud development in response to night-breaking treatment in the noninductive period in red pitaya (*Hylocereus* sp.). *HortScience*.
9. Tran, D.-H., et al. (2015). Flowering response of a red pitaya germplasm collection to lighting addition. Zenodo.
10. Xiong, R., Liu, C., Xu, M., Wei, S.-S., Huang, J.-Q., & Tang, H. (2020). Transcriptomic analysis of flower induction for long-day pitaya by supplementary lighting in short-day winter season. *BMC Genomics*, 21, 329. https://doi.org/10.1186/s12864-020-6726-6. Data: NCBI GEO GSE125083.
11. Nguyen, Q. T., Ngo, M. D., Truong, T. H., Nguyen, D. C., & Nguyen, M. C. (2021). Modified compact fluorescent lamps improve light-induced off-season floral stimulation in dragon fruit farming. *Food Science & Nutrition*, 9(5), 2390–2401.
12. Chien, Y.-H., et al. (2024). Synergistic effect of net-houses and light sources on the enhancement of off-season flowering waves and production of 'Da Hong' red-fleshed pitaya. *Scientia Horticulturae*.
13. Kafriandeni, O., et al. (2025). Control and monitoring system for lighting on dragon fruit plants. *Jurnal Media Informasi Teknologi*.
14. Yuwono, A. H., et al. (2026). An integrated IoT-based smart farming system for off-season *Hylocereus undatus* cultivation. *ICVEE*.
15. Bian, Z., Xiao, D., Yin, J., Ou, Z., & Yang, R. (2022). Design and application of intelligent supplemental light controller for pitaya based on PLC technology. *Journal of South China Agricultural University*, 43(5), 124–132.
16. Mosharafian, S., et al. (2021). Optimal lighting control in greenhouse by incorporating sunlight prediction. *Computers and Electronics in Agriculture*.
17. Serale, G., et al. (2021). A supervisory control strategy for improving energy efficiency of artificial lighting systems in greenhouses. *Energies*.
18. van Iersel, M. W., & Gianino, D. (2017). An adaptive control approach for light-emitting diode lights can reduce the energy costs of supplemental lighting. *HortScience*.
19. Afzali, S., et al. (2021). Development and implementation of an IoT-enabled optimal and predictive lighting control strategy in greenhouses. *Plants*.
20. Nam, S., & Ferrarezi, R. S. (2026). Chlorophyll fluorescence-based control of greenhouse supplemental lighting improves energy use efficiency in lettuce. *Frontiers in Plant Science*.
21. Vargas-Tierras, Y., et al. (2026). Phenological stability, fruit growth and fruit quality responses of red pitahaya under contrasting live and inert stake systems in the Ecuadorian Amazon. *Horticulturae*, 12(9), 1168. **[VERIFY author list]**
22. Chu, Y.-C., & Chang, J.-C. (2020). High temperature suppresses fruit/seed set and weight, and cladode regreening in red-fleshed 'Da Hong' pitaya (*Hylocereus polyrhizus*) under controlled conditions. *HortScience*, 55(8), 1259–1264.
23. NASA POWER Project. Prediction Of Worldwide Energy Resources, daily point data. NASA Langley Research Center.
24. Wang, M., Li, J., Li, T., et al. (2024). Light supplementation in pitaya orchards induces pitaya flowering in winter by promoting phytohormone biosynthesis. *International Journal of Molecular Sciences*, 25(9), 4794.
25. Huang, W., Yao, P., Han, B., & Zhang, X. (2027). Fruit-OIC: An anti-occlusion flower and fruit detection algorithm for dragon fruit using dynamic case mining and global feature enhancement. *Computers and Electronics in Agriculture*, 256, 112414. https://doi.org/10.1016/j.compag.2026.112414.

---
## Notes for the author (delete before submission)

1. **Verify every literature parameter in its original paper** (induction length, lamp power and hours, rest period). The rest period and lamp count per plot are assumptions, not published values.
2. **Check the data file** against the Mendeley deposit and the *Horticulturae* supplementary tables before citing, and name the real authors in Section 3.1.
3. **Numbers come from the released build** (`pitaya-flowering/results/`, 30 seeds throughout). Rows marked † do not; re-run them in the build or remove them. They are: the RF and Ridge residual hybrids (Task 1), the linear + GP/RF residual hybrids and the Ridge-meta stacking (Task 2), two of the four history-ablation rows, the support-system ANOVA and the one-at-a-time sensitivity analysis.
4. **References removed in the merge** because nothing in the text cites them: Ahmadi et al. (2026), arXiv, LED control strategies; Li et al. (2026), shaded-side lighting in yellow pitaya. Bian et al. (2022) is restored as [15] in Section 2.3; its sentence is from the title only, so read the abstract before keeping the description. It is not the only pitaya lighting controller: [13] and [14] are also dragon-fruit controllers, so the text calls it the earliest dedicated one. Xiong et al. (2020) [10] was added and read in full text (Europe PMC); its 15 °C threshold and 20–25 day bloom interval are stated in its Results, for *H. polyrhizus* in one Hainan winter, not as a tested threshold. The GEO record GSE125083 itself could not be opened (bot check); the accession is from the paper. "Xiong 2019" is cited only through the review [2]; find the original if you keep the quotation.
5. **Gate source:** the 29/19 and 27/17 °C regimes and the nine-week duration are from the abstract of [7]. Read the full text for whether the thresholds refer to emergence only.
6. **Section 3.5, reason 3:** the dataset does not record how often plots flowered, so the argument is about plausibility. Do not write that the model predicts half of what the orchard "achieved"; there is no measured figure to compare with. Flush counts from the *Horticulturae* paper would turn it into a test.
7. **Claims you can make:** relative lamp-night differences under stated assumptions; forecast error up to about 5 days has no meaningful effect; the anthesis forecast adds nothing under all three gate settings; under the night gate, knowing when a plot is ready again (readiness, or equivalently its rest length and anthesis delay) recovers almost all of the steady-state EVPI; under every gate, the anthesis delay and the induction requirement are worth nothing; a readiness signal needs a very low false-positive rate; machine-learning and hybrid bud forecasts are tied with a growth-curve baseline.
8. **Claims you must not make:** that readiness is worth more than plant parameters (that was a 300-night start-up artifact; Supplementary note S1); that the readiness result of the EVPI decomposition is gate-robust (under the day/night gate with day forecasts, temperature information is worth more; Table 7d); real-world energy savings; that the forecast beats a constant guess (the σ = 0.5 advantage is a rounding effect); that a hybrid is more accurate; that one rule captures most of the saving under every gate setting (it does not under 29/19 °C); any multimodal, cultivar-aware or closed-loop result.
9. **State the weather-join limitation explicitly.** The bud records carry days since emergence, not calendar dates, so weather cannot be matched to individual bud records even at the same site. Weather enters only as the simulator's forcing, never as a predictor. Never pair this Ecuador weather with buds observed anywhere else.
10. **Disclose** the cycle loss of the gated controller at cold settings (10 to 12% fewer cycles than rule-based), the rule's 2.5% cycle loss against continuous lighting, that confidence intervals reflect simulation variability only, and that the steady-state design was finalised after a failed convergence check (Limitation 6).
11. **HistGradientBoosting** is omitted from Section 4.2. The build specification left its `min_samples_leaf` unset, so it ran with the library default of 20 on about 55 training rows per fold, and its Task 1 score reflects that configuration rather than the method. Its result is in `benchmark_task1.csv`; it is recorded as a specification gap in `VERIFICATION.md`, not as a finding.
12. **Figures** (from `results/figures/`): Fig 1 `fig1_growth_curves.png`, Fig 2 `fig2_benchmark_forest.png`, Fig 3 `fig3_early_forecast.png`, Fig 4 `fig4_stage_confusion.png`, Fig 5 `fig5_site_weather.png` (site weather and steady-state counterfactual), Fig 6 `fig6_policy_comparison.png` (steady-state policies and forecast-error sweep; the sweep panel's y-axis spans only 35–37 lamp-nights, so say so in the caption). Supplementary note S1 figures: `figS1a_site_weather_300n.png` and `figS1b_policy_comparison_300n.png`, the same panels under 300-night accounting. Fig 2 omits models above 20 mm, so HistGradientBoosting does not appear in it. There are no figures for Sections 4.4 or 4.5.
13. **Tables** from `simulation_policies.csv`, `simulation_savings.csv`, `simulation_sweep.csv`, `simulation_counterfactual_summary.csv`, `simulation_day_gate.csv`, `simulation_day_gate_summary.csv`, `simulation_gate_band.csv`, `simulation_gate_band_summary.csv`, `evpi_decomposition.csv`, `evpi_extra.csv`, `evpi_totals.csv`, `evpi_decomposition_daynight.csv`, `evpi_decomposition_daynight_forecast.csv`, `evpi_totals_daynight.csv`, `ablation_history.csv`, `ablation_split.csv`, `benchmark_task1.csv` to `benchmark_task3.csv`, `growth_fits.csv`.
