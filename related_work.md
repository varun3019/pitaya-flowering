## 2. Related work

> **Sourcing note.** Every paper below was located through a semantic search of peer-reviewed
> indexes and read at abstract level. Quantitative values are taken from the abstracts, which
> state them explicitly. Full texts should be consulted before submission for any value that
> enters a table. Items still marked **[VERIFY]** could not be confirmed even at abstract level.

### 2.1 Photoperiodic control of flowering in pitaya

Pitaya is a long-day plant whose natural flowering season is restricted to the long-day
months. Jiang et al. [1] established the basic photoperiodic response in *Hylocereus* sp. in
Taiwan: shortening summer daylength to 8 h suppressed floral bud development at the distal
areoles, night-breaking between the September equinox and the winter solstice induced bud
formation, and the critical daylength is approximately 12 h. They also showed that the
night-breaking duration needed for flower differentiation is longer in cooler seasons — four
weeks sufficed in late autumn, against three months in winter and early spring.

Jiang [2] quantified that duration effect directly, comparing 4, 2, 1 and 0.5 h of
night-breaking. In late autumn the accumulated number of flowering shoots rose with duration
and 0.5 h failed to reach 50% flowering; time to 50% flowering was 35 days across the 1–4 h
treatments. In late spring, shoots were more responsive and the shortest time to 50%
flowering was 28 days under 4 h. These 28–35 day figures are the basis for the induction
period used in our simulation.

Temperature gates this response. Chu and Chang [3], working on potted *H. undatus* 'VN White'
in phytotrons under an inductive 14/10 h photoperiod — the same species as the dataset
analysed here — found that reproductive buds did not emerge at 25/15 °C or 27/17 °C day/night,
and emerged only once temperature reached 29/19 °C, which they identify as the minimum
requirement, with 32/22 °C optimal. Plants required nine weeks at 29/19 °C for emergence, and
temperature had no effect on vegetative bud emergence. This day/night pair, rather than a
night-temperature threshold alone, is the temperature criterion we adopt.

Jiang et al. [4] described the underlying bud staging, dividing pre-emergence development
into stages 0–3 and showing that bracteole differentiation is independent of daylength but
strongly influenced by temperature. Higher-stage buds respond more readily to night-breaking
but are more vulnerable to chilling injury, which led the authors to recommend that
night-breaking be combined with night-temperature elevation rather than applied alone.

Genotype matters as well. Tran et al. [5] screened thirty red pitaya cultivars and clones
under 4 h of night-breaking with 100 W incandescent bulbs through the 2013–14 Taiwanese
winter. Twenty-three responded, with time from treatment to flowering initiation ranging from
33 to 48 days. Their reported floral stage duration of 21–26 days is a useful external check
on the 19–21 day bud-to-anthesis interval observed in our dataset.

### 2.2 Lighting practice, lamp technology and energy

The practical literature is concerned chiefly with lamp choice and energy. Chen et al. [6]
review physiological mechanisms and technical strategies for LED supplemental lighting in
pitaya and recommend red, blue and far-red light with a 4–6 h photoperiod. The same review
characterises current field practice as lacking a theoretical basis for selecting when to
light, which is the gap this study addresses.

Nguyen et al. [7] surveyed Vietnamese growers and found incandescent lamps prevalent, with
correspondingly heavy electricity consumption. They designed 20 W compact fluorescent lamps
with emission concentrated in the red and far-red, and tested them across seven field
experiments in three provinces; one prototype matched or exceeded a 60 W incandescent control
in six of the seven. Chien et al. [8] compared 100 W incandescent against 23 W compact
fluorescent bulbs inside net-houses and open fields for 'Da Hong' red-fleshed pitaya, finding
that net-house cultivation with incandescent lighting advanced floral bud emergence by at
least two weeks in spring and produced the most flowering waves.

What these studies share is a fixed lighting schedule. Duration and lamp type are optimised;
the decision of which nights to light is not.

### 2.3 Automated lighting control for dragon fruit

Two recent systems automate the lamps themselves. Kafriandeni et al. [9] built a NodeMCU
ESP32 controller with a light-dependent resistor and relay, switching lamps when measured
light intensity falls below a threshold, with Firebase and Flutter for monitoring; they report
92.47% agreement between sensor-driven actions and the intended control logic over 5,131
recorded observations. Yuwono et al. [10] integrated an ESP32 lighting controller with a
100 Wp dual-axis tracking photovoltaic module and evaporative panel cooling, delivering
400 lux of red-blue LED light for 6 h nightly; they report floral buds within 5–7 days of
treatment against 10–14 days for manual methods, with no induction in untreated controls over
22 days.

Both are reactive. The first responds to ambient light, the second to a fixed nightly
schedule. Neither forecasts plant development, and neither examines whether a forecast would
change the decision. Our work is complementary rather than competing: we ask what a predictive
layer added to such a controller would be worth.

### 2.4 Predictive lighting control in protected horticulture

Predictive control of supplemental light is well developed for greenhouse crops. Mosharafian
et al. [11] formulate LED supplemental lighting as a constrained optimisation that minimises
electricity cost subject to the crop's daily light integral requirement, using Markov chains
to predict sunlight and incorporating variable electricity pricing. Serale et al. [12] report
19.4% cost savings from a supervisory predictive strategy deployed on a one-hectare
greenhouse over 80 days. Van Iersel and Gianino [13] show that adaptive LED control reduces
the energy cost of supplemental lighting, and Afzali et al. [14] extend predictive control to
an IoT-enabled implementation. More recently, Nam and Ferrarezi [15] drive supplemental
lighting from chlorophyll fluorescence measurements in greenhouse lettuce, improving energy
use efficiency.

Across this body of work the predicted quantity is environmental — sunlight, weather or
electricity price — or an instantaneous physiological signal. We are not aware of a
supplemental-lighting controller in any crop that is driven by a forecast of plant
developmental state.

### 2.5 Forecast error and the value of prediction

Whether a forecast improves a decision is a separate question from whether it is accurate.
The closest methodological precedent is Kuijpers et al. [16], who modelled 48-hour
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

### References for this section

1. Jiang, Y.-L., et al. (2012). The photoperiod-regulated bud formation of red pitaya
   (*Hylocereus* sp.). *HortScience*.
2. Jiang, Y.-L. (2020). Seasonal response of night-breaking on floral bud formation in red
   pitaya (*Hylocereus* sp.) in a noninductive period. *Scientia Horticulturae*.
3. Chu, Y.-C., & Chang, J.-C. (2020). Regulation of floral bud development and emergence by
   ambient temperature under a long-day photoperiod in white-fleshed pitaya (*Hylocereus
   undatus*). *Scientia Horticulturae*, 271, 109479.
4. Jiang, Y.-L., et al. (2016). Bud development in response to night-breaking treatment in the
   noninductive period in red pitaya (*Hylocereus* sp.). *HortScience*.
5. Tran, D.-H., et al. (2015). Flowering response of a red pitaya germplasm collection to
   lighting addition. Zenodo.
6. Chen, R., et al. (2025). Physiological effects and technical strategies of LED supplemental
   lighting for pitaya cultivation: a review. *PeerJ*, 13, e19720.
7. Nguyen, Q. T., et al. (2021). Modified compact fluorescent lamps improve light-induced
   off-season floral stimulation in dragon fruit farming. *Food Science & Nutrition*, 9(5).
8. Chien, Y.-H., et al. (2024). Synergistic effect of net-houses and light sources on the
   enhancement of off-season flowering waves and production of 'Da Hong' red-fleshed pitaya.
   *Scientia Horticulturae*.
9. Kafriandeni, O., et al. (2025). Control and monitoring system for lighting on dragon fruit
   plants. *Jurnal Media Informasi Teknologi*.
10. Yuwono, A. H., et al. (2026). An integrated IoT-based smart farming system for off-season
    *Hylocereus undatus* cultivation. *ICVEE*.
11. Mosharafian, S., et al. (2021). Optimal lighting control in greenhouse by incorporating
    sunlight prediction. *Computers and Electronics in Agriculture*.
12. Serale, G., et al. (2021). A supervisory control strategy for improving energy efficiency
    of artificial lighting systems in greenhouses. *Energies*.
13. van Iersel, M. W., & Gianino, D. (2017). An adaptive control approach for light-emitting
    diode lights can reduce the energy costs of supplemental lighting. *HortScience*.
14. Afzali, S., et al. (2021). Development and implementation of an IoT-enabled optimal and
    predictive lighting control strategy in greenhouses. *Plants*.
15. Nam, S., & Ferrarezi, R. S. (2026). Chlorophyll fluorescence-based control of greenhouse
    supplemental lighting improves energy use efficiency in lettuce. *Frontiers in Plant
    Science*.
16. Kuijpers, W. J. P., et al. (2022). Weather forecast error modelling and performance
    analysis of automatic greenhouse climate control. *Biosystems Engineering*, 214, 207–229.
