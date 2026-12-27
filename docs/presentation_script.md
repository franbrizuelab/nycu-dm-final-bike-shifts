# Presentation script (Group 13, Final Project)

Paper: *When Do Better Forecasts Improve Staffing? Evidence from Six Million Bike-Share Trips*.
Talk: Tuesday 2026-12-29, in class. **Strictly 8 minutes.** Slides are due with the report on Monday 2026-12-28 at 23:59.
Graded on: clarity of the story, evidence behind claims, readable figures, timing, and Q&A.

## How to use this script

- Every slide has **two versions of the speech**. The **full version** explains everything, so that you understand the slide and can choose what to stress. The **8-minute version** is what fits the limit. All the short versions in a row make a complete talk.
- The slides hold more than you can say in 8 minutes. That is on purpose. Pick what you want to stress.
- **"Know this"** is the idea to own. If you can explain it in your own words, you do not need the script.
- Times use 130 words per minute, with numbers counted as they are spoken (1,631 is seven words), plus two seconds for each slide change. The course limit is strict, so the short version is planned to end *before* 8:00, with a margin for slide changes.
- Tiers: **A** = keep. **B** = one or two sentences. **C** = show only if there is time, or keep as backup.

## The thread: one real shift

Every stage of the talk returns to the same case: **Friday 22 May 2026, the shift that starts at 17:00** (rentals from 17:00 to 18:59). It is a real day from the test year. We chose it by its forecast and not by our score: it is the test workday with the highest rain chance (paper, Figure 3). That makes it extreme, and we say so.

| Stage | Value for this shift | Where it comes from |
|---|---|---|
| Input: usual share of the day | 22.6% | feature `share`, rebuilt with `src/recent.py` |
| Input: usual size of a day | 18,251 rentals | feature `scale`, same |
| Input: rain chance tomorrow | 88%, which is 65 points above recent days | `f_p06`, `d_p06`, same |
| Input: temperature tomorrow | 58 °F, which is 15 °F below recent days | `f_tmp`, `d_tmp`, same |
| Usual pattern ("Profile") | 4,133 rentals, 21 agents | `results/staffing/recent/test/predictions.csv` |
| Model output | 0.41 of the usual pattern, so 1,709 rentals, 9 agents | same file, column `+recent` |
| What happened | 485 + 359 = 844 rentals, 5 agents | `data/recent_test_hourly.csv` |

Our model is much closer than the usual pattern, but it still books 4 agents too many. Do not hide that.

## The roadmap bar (on every slide except the title)

**PROBLEM → TASK → MEASURE → PROCESS → MODEL → SETUP → RESULTS → ANALYSIS**, with the current stage highlighted.

## The same look on every slide

- Profile (the usual pattern) is always **orange**, our model always **blue**, what really happened always **grey**. The graphics in `docs/slides/` already follow this.
- Always say "rentals", "shift", "agent", "usual pattern" and "error". Do not switch to "demand", "slot", "staff" or "MAE" once the plain word is defined.
- Headline at the top as a full sentence, one visual, at most three bullets, source in small print at the bottom.

## Timing table

| # | Stage | Slide | Tier | Speaker | Words, full | Full | Words, short | 8-min plan |
|---|---|---|---|---|---:|---:|---:|---:|
| 1 | – | When do better forecasts improve staffing? | A | A | 46 | 0:20 | 25 | 0:10 |
| 2 | PROBLEM | One rainy Friday shows the whole problem | A | A | 109 | 0:50 | 50 | 0:25 |
| 3 | PROBLEM | Too few agents and riders wait, too many and people sit idle | A | A | 79 | 0:35 | 36 | 0:15 |
| 4 | TASK | Input: only what is known at ten the night before | A | A | 109 | 0:50 | 41 | 0:20 |
| 5 | TASK | Output: fifteen numbers, one per shift, turned into agents | A | A | 100 | 0:45 | 30 | 0:15 |
| 6 | MEASURE | The score: how many rentals we miss, on average | A | A | 128 | 1:00 | 73 | 0:35 |
| 7 | MEASURE | What counts as a good score? | A | A | 132 | 1:00 | 43 | 0:20 |
| 8 | PROCESS | The whole system is five steps | A | A | 107 | 0:50 | 45 | 0:20 |
| 9 | PROCESS | Rain empties shifts, and a change says more than a level | A | B | 131 | 1:00 | 37 | 0:15 |
| 10 | PROCESS | Start from the usual pattern: usual share times recent volume | A | B | 110 | 0:50 | 46 | 0:20 |
| 11 | PROCESS | Then we tell the model how tomorrow differs | B | B | 84 | 0:40 | – | skip |
| 12 | MODEL | The model answers one question: what fraction of a usual shift? | A | B | 135 | 1:00 | 60 | 0:30 |
| 13 | MODEL | What was hard, and what did not work | B | B | 97 | 0:45 | 26 | 0:10 |
| 14 | SETUP | We tested like a supervisor lives: always predicting forward | A | B | 104 | 0:50 | 35 | 0:15 |
| 15 | RESULTS | The error falls by 38 percent on a year never seen before | A | C | 127 | 1:00 | 69 | 0:30 |
| 16 | RESULTS | The same forecast is almost useless for a different decision | A | C | 117 | 0:55 | 66 | 0:30 |
| 17 | RESULTS | Weather forecasts do most of the work | A | C | 77 | 0:35 | 29 | 0:15 |
| 18 | RESULTS | Good inputs matter more than the choice of model | C | C | 106 | 0:50 | – | skip |
| 19 | ANALYSIS | Take the weather away and the model loses almost a full agent | C | C | 67 | 0:30 | – | skip |
| 20 | ANALYSIS | Back to our Friday: each piece of weather brings the plan closer | A | C | 129 | 1:00 | 41 | 0:20 |
| 21 | ANALYSIS | We fail when the forecast itself is not sure about the rain | A | C | 136 | 1:05 | 60 | 0:30 |
| 22 | ANALYSIS | Others predict bikes. We ask what the prediction is worth | B | C | 73 | 0:35 | 19 | 0:10 |
| 23 | ANALYSIS | What we have not proven | A | C | 105 | 0:50 | 34 | 0:15 |
| 24 | – | Who did what | B | C | 64 | 0:30 | 22 | 0:10 |
| 25 | RESULTS | Before you improve a forecast, ask which decision it changes | A | C | 67 | 0:30 | 44 | 0:20 |
| | | Slide changes (24 or 21, 2 seconds each) | | | | 0:48 | | 0:42 |
| | | **Total** | | | **2539** | **20:23** | **931** | **7:52** |

---

# Part A: slide by slide

### Slide 1. When do better forecasts improve staffing?
**Stage:** none (title). **Tier A.** Full 0:20, 8-minute plan 0:10.

**On the slide**
- Title, "Group 13", course name, date. Speakers A, B, C.
- One line: "A better forecast is only useful if it changes a decision."

**Say: full version (Speaker A)**
> Hello, we are Group 13. Our project is about one question: when does a better forecast actually lead to a better decision? We study it with shared bikes in Washington, DC, and with the people who answer the phone when something goes wrong with a bike.

**Say: 8-minute version**
> Hello, we are Group 13. Our question: when does a better forecast actually lead to a better decision? We study shared bikes in Washington, DC.

**Why this slide:** the listener knows the talk is about decisions and not only about accuracy.
**Know this:** many projects stop at "our error is lower". We ask whether the lower error changes what somebody does.

### Slide 2. One rainy Friday shows the whole problem
**Stage:** PROBLEM. **Tier A.** Full 0:50, 8-minute plan 0:25.

**On the slide**

![21 agents by the usual pattern, 9 by our model, 5 really needed](slides/02_friday_agents.png)

- Friday 22 May 2026, 17:00 shift: **21** agents (usual pattern), **9** (our model), **5** (needed).
- Small: "88% chance of rain, forecast the night before".
- The roadmap bar appears here for the first time.

**Say: full version (Speaker A)**
> Let me start with one real day. It is Thursday night, the twenty-first of May 2026. Tomorrow's forecast says 88 percent chance of rain. A supervisor at a bike-share help desk must decide how many agents to book for tomorrow at five in the afternoon. An agent is a person who answers calls. If you book as on a usual Friday, you get 21 agents. Our model says 9. The day needed 5. So the usual habit wastes sixteen people. We waste four, which is better but not perfect. We will follow this Friday through the whole talk. The bar on top shows where we are.

**Say: 8-minute version**
> One real day. Tomorrow is Friday, and the forecast says 88 percent rain. How many agents does the bike help desk book for five in the afternoon? A usual Friday says 21. Our model says 9. The day needed 5. We will follow this Friday through the talk.

**Why this slide:** the problem is concrete before any method is named.
**Know this:** "needed" means the real rentals divided by 200, rounded up. It is our stand-in for need, because real call counts are not public.

### Slide 3. Too few agents and riders wait, too many and people sit idle
**Stage:** PROBLEM. **Tier A.** Full 0:35, 8-minute plan 0:15.

**On the slide**
- User: the supervisor who fixes tomorrow's roster at **22:00**.
- Two arrows: too few → riders wait. Too many → agents idle.
- Fact: the operator's 2021 contract asks for 24-hour coverage and **fewer than 5% dropped calls** a month.

**Say: full version (Speaker A)**
> Why does this matter? Because both mistakes cost something. With too few agents, riders wait. With too many, people are paid to sit idle. The operator's 2021 contract required round-the-clock coverage and fewer than five percent dropped calls. So our user is the supervisor who must fix tomorrow's plan at ten at night. The research question is: can a forecast made at that moment do better than an average of recent days, and which information makes the difference?

**Say: 8-minute version**
> Too few agents, and riders wait. Too many, and people sit idle. The supervisor must decide at ten the night before. Can a forecast do better than an average of recent days, and which information helps?

**Why this slide:** user, moment and question in one place.
**Know this:** 22:00 is a rule for us, too. Anything learned after 22:00 is not allowed as input.

### Slide 4. Input: only what is known at ten the night before
**Stage:** TASK. **Tier A.** Answers question 1, **INPUT**. Full 0:50, 8-minute plan 0:20.

**On the slide** (three real excerpts for our Friday)
- **Past rentals:** `2026-05-21 17:00` shift → 3,800 rentals.
- **Tomorrow's weather forecast:** issued Thursday, for Friday 17:00 → 88% rain, 58 °F.
- **Calendar and tonight's weather:** Friday, workday, May. 59 °F at 21:00, light rain.
- Footer: 20.6 million trips to develop, 6.3 million to test. Washington, DC, 2022 to 2026.

**Say: full version (Speaker A)**
> So what goes in? Three things. First, past rentals: how many bikes were taken in every hour, up to tonight. The day before, this same shift had 3,800. Second, tomorrow's weather forecast, as it was published before ten at night. For our Friday: 88 percent rain and 58 degrees Fahrenheit, about 14 Celsius. Third, the calendar: it is a workday in May. The data are public: 27 million trips in Washington, from 2022 to 2026. One detail matters. We use the old forecast, with its mistakes, and not the weather that really came. Nobody knows the real weather the night before.

**Say: 8-minute version**
> What goes in? Past rentals, hour by hour. Tomorrow's weather forecast, as published before ten at night: for our Friday, 88 percent rain and 58 degrees Fahrenheit. And the calendar. In total, 27 million public trips in Washington.

**Why this slide:** the listener can say what the input looks like.
**Know this:** many bike-demand studies use the observed weather. That makes the score look better, but a supervisor could never use it.

### Slide 5. Output: fifteen numbers, one per shift, turned into agents
**Stage:** TASK. **Tier A.** Answers question 3, **OUTPUT**. Full 0:45, 8-minute plan 0:15.

**On the slide**

![Agents booked by our model for each of the 15 shifts of Friday](slides/05_output_15_shifts.png)

- Our model's agents for Friday, 06:00 to 20:00: **4, 7, 7, 5, 4, 4, 5, 5, 6, 8, 9, 9, 8, 6, 4**. The 17:00 bar is highlighted.
- Rule: agents = expected rentals ÷ **200**, rounded up. "200 is our assumption."
- 1,709 ÷ 200 = 8.5 → **9 agents**.

**Say: full version (Speaker A)**
> And what comes out? Fifteen numbers, one for each two-hour shift that starts between six in the morning and eight at night. Each number is the rentals we expect. Then we divide by 200 and round up, and that is the number of agents. For Friday at five we expect 1,709 rentals, so we book nine. The 200 is our own assumption, because no call data are public. We will test later how much it matters. The shifts overlap, so we judge each shift alone and never add them up to a headcount.

**Say: 8-minute version**
> What comes out? Fifteen numbers: the rentals we expect in each two-hour shift. Divide by 200, round up, and you have the agents. The 200 is our assumption.

**Why this slide:** the exact form of the answer is visible.
**Know this:** the model predicts rentals. Agents are a simple rule on top, so you can change the 200 without training anything again.

### Slide 6. The score: how many rentals we miss, on average
**Stage:** MEASURE. **Tier A.** Answers question 4, **MEASUREMENT**. Full 1:00, 8-minute plan 0:35.

**On the slide** (worked example, four shifts of our Friday)

![Real, predicted and usual rentals for four shifts, with the misses and their average](slides/06_average_miss.png)


| Shift | Really happened | Our model | Miss | Usual pattern | Miss |
|---|---:|---:|---:|---:|---:|
| 08:00 | 1,294 | 1,347 | 53 | 2,639 | 1,345 |
| 10:00 | 626 | 665 | 39 | 1,293 | 667 |
| 14:00 | 992 | 1,155 | 163 | 2,216 | 1,224 |
| 17:00 | 844 | 1,709 | 865 | 4,133 | 3,289 |
| **Average miss** | | | **280** | | **1,631** |

- One line: error = average of |predicted − actual|. The technical name is mean absolute error (MAE).
- "Lower is better. Perfect = 0. One agent = 200."

**Say: full version (Speaker A)**
> How do we know if the answer is good? We ask one simple thing: on average, by how many rentals do we miss? Look at four shifts of our Friday. At ten in the morning we expected 665 and got 626, so we miss by 39. At five we miss by 865. Average the misses, and you get 280. The usual pattern misses by 1,631. Too high and too low both count, so mistakes cannot cancel out. Lower is better, and zero is perfect. We chose this score because it has a unit the supervisor understands. A miss of 200 rentals is about one agent.

**Say: 8-minute version**
> How do we score it? On average, by how many rentals do we miss? On Friday at ten we expected 665 and got 626: a miss of 39. At five we miss by 865. Over these four shifts the average is 280. The usual pattern misses by 1,631. Zero is perfect.

**Why this slide:** the listener can compute the score by hand.
**Know this:** the four shifts are only an illustration. The reported score averages all 5,475 test shifts.

### Slide 7. What counts as a good score?
**Stage:** MEASURE. **Tier A.** Full 1:00, 8-minute plan 0:20.

**On the slide**

![Scale from 771 to 0 with our result hidden](slides/07_scale_question.png)

- **771** average by type of day and hour (trivial) · **475** copy last week · **400** usual pattern · **340** the bar we set · **0** perfect. Our score is hidden: "?".
- Test: 365 days, 5,475 shifts, 2,034 rentals in an average shift.
- Secondary: share of shifts within one agent (usual pattern 54%), agents short, agents idle.

**Say: full version (Speaker A)**
> To read a score you need something to compare with. An average shift has about two thousand rentals. If you just use the long-run average for that hour, you miss by 771. If you copy last week, 475. The usual pattern, an average of recent days, misses by 400. That is the one to beat. Before the test we also set a bar: the model must cut that error by at least fifteen percent, to 340, or it is not worth the extra complexity. We test on 365 days, a whole year the model had never seen. We also count how often the plan is within one agent, and how many agents are short or idle.

**Say: 8-minute version**
> Now the whole test year. Copy last week, and you miss by 475. The usual pattern, an average of recent days, misses by 400. That is the one to beat, and our bar was 340.

**Why this slide:** later numbers get a scale.
**Know this:** the usual pattern is a strong rival. It already follows the season and the growth of the system.

### Slide 8. The whole system is five steps
**Stage:** PROCESS. **Tier A.** Answers question 2, **PROCESSING**. Full 0:50, 8-minute plan 0:20.

**On the slide**

![The five steps, with our Friday going through each one](slides/08_pipeline_friday.png)

- The paper's Figure 2, redrawn with larger text and with our Friday under each box: ① hourly counts and forecast → ② 17:00 shift → ③ usual pattern 4,133, rain 65 points above recent days → ④ × 0.41 → ⑤ 1,709 rentals, 9 agents.

**Say: full version (Speaker A)**
> Now, how do we get from the input to the output? In five steps. One: raw data, the trips and the forecast. Two: we count rentals per shift and line up the forecast with the same hours. Three: we compute the usual pattern, and how tomorrow differs from it. Four: a model decides how far to move away from the usual pattern. Five: rentals become agents. Under the figure you see our Friday go through. It enters as plain counts and leaves as nine agents. The two blue boxes are our own design, so we look at them more closely. And now I hand over to B.

**Say: 8-minute version**
> How do we get there? Five steps. Raw data. Count rentals per shift. Compute the usual pattern, and how tomorrow differs from it. A model decides how far to move away from usual. Then rentals become agents.

**Why this slide:** a map of the method before any detail.
**Know this:** steps 1 and 2 are bookkeeping. The idea is in step 3: start from the usual day and model only the difference.

### Slide 9. Rain empties shifts, and a change says more than a level
**Stage:** PROCESS. **Tier A.** Full 1:00, 8-minute plan 0:15.

**On the slide**

![Rentals fall with the chance of rain and with a sudden chill](slides/09_rain_and_change.png)

- Panels (a) and (b) of the paper's Figure 1, redrawn larger. The black line is workdays, the grey line days off.
- Callouts: "up to 40% rain: almost normal", "above 80%: half".
- Link strength with the departure from the usual pattern: temperature 0.12, **change in temperature 0.36** (0 = none, 1 = perfect).

**Say: full version (Speaker B)**
> Thank you. Before we built anything, we looked at the development data, which means the earlier years, up to November 2025. This plot shaped our design. The line at 100 is a usual day. To the right, the forecast chance of rain grows. Up to forty percent, almost nothing happens. Above eighty percent, half of the rentals disappear. Our Friday, with 88 percent, sits at that far end. The second plot shows temperature, compared with recent days. A sudden chill cuts rentals and sudden warmth lifts them. The temperature by itself says little, 0.12 on a scale from zero to one. The change says three times as much, 0.36. The reason is simple: the usual pattern already knows that it is May.

**Say: 8-minute version**
> This plot shaped the design. The line at 100 is a usual day. Up to 40 percent chance of rain, little changes. Above 80, half of the rentals disappear. And a sudden chill cuts them too.

**Why this slide:** the design choices come from evidence.
**Know this:** all of this uses development data only. The test year was not touched.

### Slide 10. Start from the usual pattern: usual share times recent volume
**Stage:** PROCESS. **Tier A.** Full 0:50, 8-minute plan 0:20.

**On the slide**

![22.6 percent times 18,251 is 4,133 rentals](slides/10_usual_pattern.png)

- **22.6%** (usual share of the 17:00 shift, last 4 weeks) × **18,251** (rentals on a recent workday, last 2 weeks) = **4,133 rentals → 21 agents**.
- Small: "only days of the same type: workdays with workdays, days off with days off".

**Say: full version (Speaker B)**
> So step three starts with the usual pattern. In our paper it is called Profile. It is only one multiplication. On recent workdays, the five o'clock shift had 22.6 percent of the day's rentals. A recent workday had about 18 thousand rentals. Multiply them and you get 4,133, or 21 agents. We take four weeks for the share, because the shape of a day is stable. We take two weeks for the volume, because the system is growing. There is no machine learning here. On a normal day it works well. But it cannot see that tomorrow it will rain.

**Say: 8-minute version**
> So we start from the usual pattern. The five o'clock shift normally has 22.6 percent of the day. A recent workday has 18 thousand rentals. Multiply: 4,133, or 21 agents. But this cannot see the rain.

**Why this slide:** the main baseline is fully understood, because every result is measured against it.
**Know this:** a weekend is compared only with weekends and holidays. That is why the share needs four weeks: two weeks have only four weekend days.

### Slide 11. Then we tell the model how tomorrow differs
**Stage:** PROCESS. **Tier B.** Full 0:40, 8-minute plan skip.

**On the slide** (one row per group, with Friday's real values)

| We add | For our Friday, 17:00 |
|---|---|
| Rain chance | 88% |
| Other weather | 58 °F, sky 93% cloudy |
| Change from recent days | rain **+65 points**, temperature **−15 °F** |
| Recent surprise | yesterday had 86% of its expected volume |

- "36 inputs in total, added one group at a time."

**Say: full version (Speaker B)**
> Next we describe what is different tomorrow. The rain chance: 88 percent. The rest of the weather: 58 degrees and cloudy. Then the change from recent days: rain is 65 points higher and it is 15 degrees colder. And the recent surprise: yesterday already had only 86 percent of the rentals we would expect. In total the model gets 36 inputs. We add them one group at a time, so that we can see what each group is worth.

**Say: 8-minute version**
> *Skip. Slide 12 names the inputs in one sentence.*

**Why this slide:** the listener sees the actual model input.
**Know this:** adding groups step by step is itself the experiment. The results slide shows the gain of each step.

### Slide 12. The model answers one question: what fraction of a usual shift?
**Stage:** MODEL. **Tier A.** Full 1:00, 8-minute plan 0:30.

**On the slide**

![36 inputs go into 400 trees, which answer 0.41 of the usual](slides/12_model_fraction.png)

- Friday: 36 inputs → **0.41** → 0.41 × 4,133 = **1,709 rentals** → **9 agents**. Really: 844, 5 agents.

**Say: full version (Speaker B)**
> Step four is the model. We use boosted trees. One tree is a short list of yes-or-no questions, such as: is the rain chance above eighty percent? Is it the afternoon? Each new tree corrects what the earlier ones got wrong. Here there are 400 small trees. The answer is a fraction of the usual pattern. For our Friday it says 0.41. So 4,133 becomes 1,709 rentals, and nine agents. Why trees? The rain effect is flat and then drops, and it depends on the hour. A straight line cannot do that. We also have only about 21 thousand rows, so we preferred a small model that we could tune again every season. We did not try neural networks.

**Say: 8-minute version**
> So a model gets 36 inputs, such as the rain chance and the change from recent days. It is made of 400 small decision trees, and each one corrects the ones before. It answers with a fraction of the usual pattern. For Friday, 0.41. That gives 1,709 rentals, nine agents.

**Why this slide:** input and output of the model on the same real case.
**Know this:** predicting a fraction was meant to help when the system grows. By itself it did not help, and we say so on the next slide.

### Slide 13. What was hard, and what did not work
**Stage:** MODEL. **Tier B.** Full 0:45, 8-minute plan 0:10.

**On the slide**
- **Data:** real weather would be cheating → archived forecasts. Rain comes in 6-hour blocks.
- **First version:** error halved, decision gained **1.41 rentals a day** (interval −3.49 to 6.11).
- **Dead ends:** predicting a fraction, by itself: **−9**. "Change" inputs: **44** in development, **3** in the test.

**Say: full version (Speaker B)**
> Not everything worked. Our first study, on data from 2012, tried to pick the single busiest shift. We halved the forecast error, and the decision gained only about 1.4 rentals a day. That surprise changed our question. The data were difficult too. Using the real weather would be cheating, so we needed archived forecasts, and their rain chance covers six hours at once. And one of our favourite ideas, comparing the forecast with recent days, saved 44 in development but only 3 in the final test. We report that as not confirmed.

**Say: 8-minute version**
> Not everything worked. In our first study we picked only the busiest shift. We halved the error, and the decision hardly improved. That changed our question.

**Why this slide:** the course asks for challenges and dead ends, and honesty builds trust.
**Know this:** after seeing the 2012 test we could not reuse it, so we moved to new data from 2022 to 2026.

### Slide 14. We tested like a supervisor lives: always predicting forward
**Stage:** SETUP. **Tier A.** Full 0:50, 8-minute plan 0:15.

**On the slide**

![Eight seasons to choose the model, then four test seasons](slides/14_timeline.png)

- 2022 → Nov 2025 development (8 seasons predicted in turn), Dec 2025 → Nov 2026 **test** (4 seasons).
- "Rules written down first. Test year downloaded after."
- Rivals: last week, usual pattern, linear model, random forest.
- Leak check: we overwrote all later data and no input changed.

**Say: full version (Speaker B)**
> How do we make sure this is fair? The model always learns from the past and predicts the next season, just as in real life. We never shuffle the dates. We chose everything on eight seasons up to November 2025. Then we wrote down the rules, and only after that we downloaded the test year. We also checked for leaks. We overwrote all the later data with nonsense, and no input changed. Every model got the same seasons. Some extra comparisons were added after the test. They changed no choice, and the paper marks them. With that, C will show you the results.

**Say: 8-minute version**
> To test fairly, we always learn from the past and predict the next season. We wrote down the rules first, and only then downloaded the test year.

**Why this slide:** trust in the numbers that follow.
**Know this:** a random split would let the model see Tuesday when it predicts Monday.

### Slide 15. The error falls by 38 percent on a year never seen before
**Stage:** RESULTS. **Tier A.** Full 1:00, 8-minute plan 0:30.

**On the slide**

![The same scale with our result, 247](slides/15_scale_with_answer.png)

- The scale from slide 7 again, with the answer: 771 · 475 · 400 · 340 (bar) · **247 (ours)** · 0.
- Gain **153 rentals per shift**, 95% interval **122 to 186**. Better in 4 of 4 seasons.
- Within one agent: **54% → 70%** of shifts.

**Say: full version (Speaker C)**
> Thank you. Remember the scale: the usual pattern misses by 400, and our bar was 340. Our model misses by 247. That is 38 percent less, and it is better in all four seasons. The gain is 153 rentals per shift. If we resample the weeks of the year, it stays between 122 and 186, so chance alone is a poor explanation. In agents, this is about three quarters of a person per shift. Before, 54 percent of the shifts were within one agent. Now it is 70 percent. That also means that three in ten shifts are still off by more than one agent.

**Say: 8-minute version**
> The result: the usual pattern misses by 400, our model by 247. That is 38 percent less, and better in all four seasons. The gain is 153 rentals, and it stays between 122 and 186 when we resample the year. Shifts within one agent go from 54 to 70 percent.

**Why this slide:** the main result, on a scale the listener already knows.
**Know this:** the 95% interval comes from redrawing the year in seven-day blocks, 5,000 times. This comparison was the only one named as primary before the test.

### Slide 16. The same forecast is almost useless for a different decision
**Stage:** RESULTS. **Tier A.** Full 0:55, 8-minute plan 0:30.

**On the slide** (paper Table 4, simplified)

![The error differs a lot between methods, the one-shift result does not](slides/16_two_decisions.png)


| Method | All 15 shifts: error | One extra shift: % of the best possible |
|---|---:|---:|
| Fixed rule | 771 | 96.8% |
| Usual pattern | 400 | 96.4% |
| Our model | **247** | **97.1%** |

- One shift: our model gains **10** rentals a day over the rule, interval **−10 to 33**. Not a reliable gain.

**Say: full version (Speaker C)**
> But here is what we find most interesting. Suppose the supervisor can add only one extra shift tomorrow, and wants the busiest one. A fixed rule, always the same hour for that type of day, already gets 97 percent of the best possible result. Our model gets 97 percent too. Its error is a third of the rule's, but the gain is only ten rentals a day, and it could be zero. Why? To pick one shift, you only need the order of the shifts, and that order hardly changes. To staff every shift, you need the size, and the size changes with the weather. So the value of a forecast depends on the decision.

**Say: 8-minute version**
> But now change the decision. Suppose you can add only one extra shift. A fixed rule already gets 97 percent of the best possible result. Our much better forecast also gets 97. To pick one shift you only need the order, and the order hardly changes. To staff every shift you need the size. So the value of a forecast depends on the decision.

**Why this slide:** this is our main message and what makes the project different.
**Know this:** both columns use the same model, the same year and the same forecasts. Only the decision changes.

### Slide 17. Weather forecasts do most of the work
**Stage:** RESULTS. **Tier A.** Full 0:35, 8-minute plan 0:15.

**On the slide**

![Error saved by each group of inputs](slides/17_information.png)

- The paper's Figure 4, redrawn larger. The two blue bars: **−83** rain chance, **−36** temperature, wind and cloud.
- "Without weather forecasts: only **8%** better than the usual pattern."

**Say: full version (Speaker C)**
> So which information makes the difference? We start at 400 and add one group at a time. The rain chance alone saves 83. Temperature, wind and clouds save another 36. The grey steps are small, and we cannot tell them apart from zero. Without the weather forecast, machine learning is only 8 percent better than the usual pattern. So the model is not magic. It is a good way to use the weather forecast.

**Say: 8-minute version**
> Which information helps? The rain chance alone saves 83. Temperature, wind and clouds save another 36. Without weather forecasts, we are only 8 percent better than usual.

**Why this slide:** it answers the second half of the research question.
**Know this:** the 8% is a separate model (400 → 369) that predicts rentals directly without any forecast. The first grey bar (−23) is a related model that predicts a fraction. That is why the two numbers differ.

### Slide 18. Good inputs matter more than the choice of model
**Stage:** RESULTS. **Tier C.** Full 0:50, 8-minute plan skip.

**On the slide**

![Error of the linear model, raw inputs, random forest and our model](slides/18_rivals.png)


| Test error (added after the test) | |
|---|---:|
| Boosted trees, 18 raw inputs | 308 |
| Linear model with weather | 333 |
| Random forest, our 36 inputs | 274 |
| **Boosted trees, our 36 inputs** | **247** |

- Against the random forest: **15** better in development (9 to 21), **27** in the test (19 to 36). 12 of 12 seasons.

**Say: full version (Speaker C)**
> Is it the model or the inputs? If we give the same kind of model only the raw inputs, the error goes from 247 up to 308. If we keep our inputs and change the model to a random forest, which is another way to combine trees, it goes to 274. So the inputs matter more. The forest is our strongest rival. We beat it in all twelve seasons, but on rainy days and days off in development, that lead is not clear. These comparisons came after the test, so we treat them as exploratory.

**Say: 8-minute version**
> *Skip. Keep this slide after slide 25 as a backup for Q&A.*

**Why this slide:** the ablation (removing parts to see what they do) and the strongest rival.
**Know this:** the linear model was part of the original plan. The raw-input model and the forest were added later.

### Slide 19. Take the weather away and the model loses almost a full agent
**Stage:** ANALYSIS. **Tier C.** Full 0:30, 8-minute plan skip.

**On the slide**

![Extra error when one group of inputs is scrambled](slides/19_scrambled_inputs.png)

- All weather forecasts **167** · calendar and shift **74** · recent rentals **39** · rental history **30** · tonight's weather **3**.

**Say: full version (Speaker C)**
> Here we check what the finished model really relies on. We scramble one group of inputs and see how much worse it gets. Without the weather forecasts, the error grows by 167 rentals, which is almost one agent per shift. The calendar is next, with 74. Tonight's weather hardly matters. One warning: this shows what the model uses, not what is irreplaceable.

**Say: 8-minute version**
> *Skip. Keep this slide after slide 25 as a backup for Q&A.*

**Why this slide:** key effects in the unit of the decision.
**Know this:** some inputs carry the same information. If one is removed before training, the model can often use another.

### Slide 20. Back to our Friday: each piece of weather brings the plan closer
**Stage:** ANALYSIS. **Tier A.** Full 1:00, 8-minute plan 0:20.

**On the slide**

![Agents needed and booked over the whole Friday](slides/20_friday_all_day.png)

- The left panel of the paper's Figure 3, redrawn larger, with the 17:00 shift marked.
- Expected rentals for 17:00, as information is added: usual pattern **4,133** → + rain **2,678** → + other weather **1,859** → final **1,709**. Really **844**.
- Whole day, agents off in total: usual pattern **110**, linear model **32**, ours **17**.

**Say: full version (Speaker C)**
> Let us go back to our Friday. Grey bars are the agents needed, orange is the usual pattern, blue is our model. At five o'clock, the usual pattern expects 4,133 rentals. With the rain chance, the model goes down to 2,678. With all the weather, 1,859. The final model says 1,709. In reality there were 844. Over the whole day, the usual pattern is 110 agents off, and we are 17 off. This is an extreme day. On an average day it is 30 against 19. And notice that we were still too high. That is our typical mistake.

**Say: 8-minute version**
> Back to our Friday. Grey is what was needed, orange the usual pattern, blue our model. Over the day, the usual pattern is 110 agents off. We are 17 off. But at five we were still too high.

**Why this slide:** the thread closes. The listener sees every method on one real case.
**Know this:** "agents off in total" adds the misses of 15 overlapping shifts. It is a way to compare plans and not a number of people.

### Slide 21. We fail when the forecast itself is not sure about the rain
**Stage:** ANALYSIS. **Tier A.** Full 1:05, 8-minute plan 0:30.

**On the slide** (paper Table 8)

![Expected and real rentals on the three worst days](slides/21_worst_days.png)


| 2026 | Forecast | What happened | We said | Real |
|---|---|---|---:|---:|
| Mon 10 Aug, 17:00 | 56% rain, 90 °F | Sudden storm | 3,885 | 1,652 |
| Sun 28 Jun, 13:00 | 28% rain, 79 °F | Rain all day | 2,998 | 813 |
| Sat 26 Sep, 16:00 | 53% rain, 66 °F | Rain, 59 °F | 3,021 | 850 |

- **28 of the 30** largest errors: we said too many. **All 30** on wet days.

**Say: full version (Speaker C)**
> So where do we fail? These are our three worst days, and all have the same story. The forecast was not sure, and then it rained. On the tenth of August it was hot and dry until a storm came at five. We expected almost four thousand rentals and got 1,652. On the June Sunday it rained every hour from six in the morning to four in the afternoon, and the forecast had said only 28 percent. Of our thirty largest errors, all were on wet days, and in 28 we expected too many. The model chooses the middle between a dry day and a wet day. A bigger model cannot fix that. The first thing we would try is a second forecast at six in the morning.

**Say: 8-minute version**
> That is our typical mistake. On the tenth of August it was hot and dry, until a storm came at five. We expected almost four thousand rentals and got 1,652. Of our thirty largest errors, all were on wet days. The first fix to try is a second forecast at six in the morning.

**Why this slide:** honest failure analysis with a next step.
**Know this:** when rain is 50–50, the middle is a reasonable bet on average, but it is wrong on both kinds of day.

### Slide 22. Others predict bikes. We ask what the prediction is worth
**Stage:** ANALYSIS. **Tier B.** Full 0:35, 8-minute plan 0:10.

**On the slide**
- Many demand studies use the weather that really happened. **We use only the forecast of the night before.**
- Gammelli et al. (2022): better forecasts do not automatically give better bike inventories.
- Ban and Rudin (2019): staffing from data cut nurse staffing cost by up to 24%.
- Ours: **two decisions, one system, and a price for each piece of information.**

**Say: full version (Speaker C)**
> How is this different from earlier work? Many studies predict bike rentals, but often with the weather that really happened. We only use what was known the night before. Others have shown that better forecasts do not always give better bike inventories, and that data can lower the cost of nurse staffing. What we add is a comparison of two decisions on the same system, and the value of each piece of information.

**Say: 8-minute version**
> Many earlier studies use the weather that really happened. We use only the forecast, and we compare two decisions.

**Why this slide:** our contribution against the literature.
**Know this:** the scores of these papers cannot be ranked against ours. Data, units and horizons differ.

### Slide 23. What we have not proven
**Stage:** ANALYSIS. **Tier A.** Full 0:50, 8-minute plan 0:15.

**On the slide**

![Seoul check, and roster cost saved for 100 to 400 rentals per agent](slides/23_limits.png)

- **Rentals are not calls.** In Seoul, a rule for busy hours was near the rental peak on 70 of 80 days, but near the peak of bicycle fault reports on only 48.
- **200 rentals per agent is assumed.** From 100 to 400, and with cost ratios from 1:1 to 10:1, the plan still costs **33 to 39%** less.
- One city, one test year.

**Say: full version (Speaker C)**
> We must be clear about what we did not prove. The most important limit: rentals are not calls. We checked this in Seoul, where fault reports are public. A rule that finds the busy rental hour on 70 of 80 days finds the peak of fault reports on only 48. The 200 rentals per agent is also our assumption. We tried from 100 to 400, and the saving in roster cost stays between 33 and 39 percent. So the size of the team would change, but the advantage would not. And this is one city and one test year.

**Say: 8-minute version**
> What have we not proven? Rentals are not calls. And 200 per agent is assumed. But from 100 to 400, the plan still costs 33 to 39 percent less.

**Why this slide:** we name the weak points before the audience does.
**Know this:** roster cost counts idle agents and missing agents, with a missing one costing 1 to 10 times more. It is a simulation and not real money.

### Slide 24. Who did what
**Stage:** none. **Tier B.** Full 0:30, 8-minute plan 0:10.

**On the slide**
- One line per member: placeholder name, task, sections. **Names and roles must be confirmed by each member.** Copy them from the final report, so that both agree.
- "AI use: Claude Code proposed the detailed design, wrote the code, ran the experiments and drafted the text of the new study. The team set the question and the test rules, asked for newer data and approved the final test. OpenAI Codex helped with the first study."
- Link to the public repository.

**Say: full version (Speaker C)**
> Here is who did what. One member brought the original idea and the first study, another led this version, and the others checked the data, the method, the results and the slides. AI tools proposed the detailed design, wrote the code and drafted the text. We set the question and the test rules, and we approved the final test. The paper says exactly how.

**Say: 8-minute version**
> Here is who did what. AI tools wrote the code and drafted the text. The question and the test rules were ours.

**Why this slide:** required by the course.
**Know this:** be ready to explain your own part in one sentence without notes.

### Slide 25. Before you improve a forecast, ask which decision it changes
**Stage:** RESULTS. **Tier A.** Full 0:30, 8-minute plan 0:20.

**On the slide**
- One extra shift → **a fixed rule is enough** (97% of the best possible).
- A full roster → **use the forecast** (error 400 → 247, −38%).
- Only one thing to add? **Tomorrow's rain chance.**
- Large: "Which decision does your forecast change?"

**Say: full version (Speaker C)**
> So, what should you remember? If you only choose one extra shift, a simple rule is enough. If you plan the whole day, use a forecast: it cut the error by 38 percent. And if you can add only one thing, add tomorrow's chance of rain. Before you improve a forecast, ask which decision it will change. Thank you. We are happy to take your questions.

**Say: 8-minute version**
> So remember: for one extra shift, a simple rule is enough. For a full day, use the forecast. And if you can add only one thing, add tomorrow's chance of rain. Before you improve a forecast, ask which decision it will change. Thank you.

**Why this slide:** one sentence to take home and one action for the user.
**Know this:** this returns to the question on slide 1. Leave this slide up during Q&A.

---
# Part B: extra preparation

## B1. Five Q&A cards

**1. "Rentals are not support calls. Why should I believe the staffing result?"** (slides 5, 23)
You are right, and it is our main limit: we found no public call data for Washington. In Seoul, a rule that came near the rental peak on 70 of 80 days came near the peak of fault reports on only 48, so the link is imperfect. What we can say is that the saving does not depend on the 200: from 100 to 400 rentals per agent and five cost ratios, all 25 combinations save 33 to 39%.

**2. "You added comparisons after seeing the test. Did you tune on the test year?"** (slides 14, 18)
No. The main comparison, the model and the 15% bar were written down before we downloaded the test year, and that result is 153 rentals, interval 122 to 186. The raw-input comparison, the forest and the stress tests came later, under rules written before we ran them, and they changed no choice. For those we rely on development, where our inputs beat the raw ones in 8 of 8 seasons.

**3. "Do you need machine learning? Would a linear model or another method do the same?"** (slides 15, 18)
Linear is a good start: it takes the error from 400 to 333. Ours reaches 247, which is 85 better (interval 70 to 101), and it wins in all 12 seasons. The random forest is closer, at 274, so the inputs matter more than the exact method. We did not try neural networks.

**4. "How do you know that no future information leaked in?"** (slides 4, 14)
We use the newest forecast that was at least four hours old at 22:00. We also overwrote all later rentals, weather and forecasts with false values, and no input for that date or earlier changed. One assumption remains: the archive stores when a forecast was made and not when it arrived, which is why we ask for four hours.

**5. "Your model is still wrong in 30% of the shifts. Is it useful?"** (slides 15, 20, 21)
Within one agent goes from 54% to 70% of shifts, and the error falls by 153 rentals, about three quarters of an agent per shift. The rest is mostly rain that the forecast is unsure about: of the 30 largest errors, all are on wet days and 18 have a rain chance between 20 and 60%. For those days we would add a forecast at 06:00 or keep a few agents on call.

## B2. Details that did not make the cut

- **The day before our Friday went the other way.** On Thursday 21 May the forecast for 17:00 also said 86% rain, but people still rode: 3,800 rentals. The usual pattern said 4,204 and our model said 2,179, far too low. It is one of only two too-low cases among our 30 largest errors. A high rain chance is a good bet and not a guarantee.
- **Why the error is measured in rentals even though the model predicts a fraction.** Each training row is weighted by the square of its usual pattern. A mistake on a busy shift therefore counts as much as it does in rentals.
- **Planning when a missing agent is worse than an idle one.** If one missing agent costs as much as three idle ones, the cheapest plan books enough for 75% of cases. We trained the model for that target too. The cost falls from 3.32 to 2.09 idle agents per shift, which is 37%. The usual pattern got a safety buffer as well, so the comparison is fair.
- **Why choosing inputs by correlation is not enough.** We kept the 18 inputs with the strongest link to the target. When predicting the fraction, that ranking never keeps the hour of the shift (0.04), because the hour only matters together with other inputs. All 36 inputs do better by 23 in development (17 to 30).
- **A choice that the test did not reward.** Predicting rentals directly with the same inputs scored 241 on the test year, slightly better than our 247. We chose the fraction in development (230 against 252) and kept it.
- **Why "change" helped in development and not in the test.** With only the last 365 days of training data, it still helps by 15 on the test year (−1 to 31). With two years or more, at most 3. Perhaps trees learn the change by themselves once they have seen enough years. This fits, but it is not proof.
- **Did we search enough settings?** Tuning often picked the largest settings allowed. With a larger grid, the development error only moves from 230 to 229.
- **The formal test.** Besides the interval we used the Diebold–Mariano test, a standard way to compare two forecasts, with a correction for making many comparisons. Our model against each rival gives p < 0.001.

## B3. Figure table

Every graphic is a wide PNG in `docs/slides/`, made to sit under the headline of a 16:9 slide. The headline is not inside the image, so type it on the slide. `src/slide_graphics.py` draws them from the saved results. To rebuild them: `python src/slide_graphics.py`.

If a slide has a graphic that already shows a number, do not repeat that number in a bullet. **Do not shrink a graphic below about 90% of the slide width**, or its text becomes too small.

| Slide | Graphic | Same content in the paper |
|---|---|---|
| 1 | title only | – |
| 2 | `docs/slides/02_friday_agents.png` | only in the results files: our Friday |
| 3 | text, two arrows | – |
| 4 | three real data excerpts, typed | – |
| 5 | `docs/slides/05_output_15_shifts.png` | only in the results files: our Friday |
| 6 | `docs/slides/06_average_miss.png` | only in the results files: our Friday |
| 7 | `docs/slides/07_scale_question.png` | Table 3 |
| 8 | `docs/slides/08_pipeline_friday.png` | Figure 2 |
| 9 | `docs/slides/09_rain_and_change.png` | Figure 1, panels a and b |
| 10 | `docs/slides/10_usual_pattern.png` | only in the results files: our Friday |
| 11 | small table, typed | – |
| 12 | `docs/slides/12_model_fraction.png` | only in the results files: our Friday |
| 13 | three short items | – |
| 14 | `docs/slides/14_timeline.png` | Section 6.1 |
| 15 | `docs/slides/15_scale_with_answer.png` | Table 3 |
| 16 | `docs/slides/16_two_decisions.png` | Table 4 |
| 17 | `docs/slides/17_information.png` | Figure 4 |
| 18 | `docs/slides/18_rivals.png` | Tables 3 and 7 |
| 19 | `docs/slides/19_scrambled_inputs.png` | Section 8.1 |
| 20 | `docs/slides/20_friday_all_day.png` | Figure 3, left panel |
| 21 | `docs/slides/21_worst_days.png` | Table 8 |
| 22 | text | – |
| 23 | `docs/slides/23_limits.png` | Sections 7.1 and 9 |
| 24 | roles | – |
| 25 | closing sentence | – |

The paper's own figures are in `docs/figures/` (PNG) and `paper/figures/staffing_*.pdf`. Use them if you want a figure exactly as printed. Their text is small on a projector. The second panel of Figure 3, a suddenly warm day, is a good backup for Q&A: `docs/figures/staffing_two_days.png`.

**Do not use these older figures:** `paper/figures/pipeline.pdf`, `hours.pdf`, `near_tie.pdf` and `sensitivity.pdf` (first study), everything in `results/staffing/recent/test/*.pdf` and `*.png` (older style), and `paper/options/2_information.*` (still shows 401 instead of 400).

## B4. Delivery notes

**Speakers.** A: slides 1 to 8 (problem, task, score, overview). B: slides 9 to 14 (method and test rules). C: slides 15 to 25 (results and conclusion). In the short version: A 2:40, B 1:30, C 3:00. If C's part feels long, give slides 22 to 24 to A.
Handoffs: end of slide 8, "And now I hand over to B." End of slide 14, "With that, C will show you the results." Say them in the short version too. They are already counted in its times.

**How to prepare so that it does not sound read.** For each slide, learn only the first sentence, the number, and "Know this". Then explain it in your own words. Use the 8-minute text when time is short or nerves are high.

**Rehearsal plan**
1. Each speaker explains their slides from the "Know this" lines alone, without the script.
2. Full run with the 8-minute text and a stopwatch. Target checkpoints: end of slide 5 at 1:33, slide 8 at 2:54, slide 14 at 4:34, slide 17 at 5:55, slide 21 at 6:49, end at 7:52.
3. Full run with free speech. Speakers add details, but must reach the same checkpoints.
4. One run with a listener who does not know the project. Ask them the four questions: what goes in, how is it processed, what comes out, how is it scored?

**If you are late, cut in this order**
1. **Slides 11, 18 and 19** are already skipped in the short version. Move 18 and 19 after slide 25 as backup for Q&A.
2. **Slide 22:** merge into slide 9 with one sentence: "Many studies use the real weather. We use only the forecast." Saves about 10 seconds.
3. **Slide 13:** say it in one sentence over slide 14: "Our first study halved the error and changed almost nothing, so we changed the question." Saves about 5 seconds.
4. **Slide 10:** merge into slide 12: "A usual Friday gives 4,133 rentals. The model says 0.41 of that." Saves about 10 seconds.
5. **Slide 3:** merge into slide 2 and keep only the research question. Saves about 5 seconds.
6. **Never cut:** 4, 5, 6, 8, 15, 16, 25. They hold the four questions and the main message.

**If you are early:** add sentences from the full version of slide 16 first, then slide 20.

**Opening line:** "Our question: when does a better forecast actually lead to a better decision?"
**Closing line:** "Before you improve a forecast, ask which decision it will change."

## B5. Numbers sheet

The paper (`paper/staffing.tex`) and `results/staffing/recent/` are the source of truth. "R" means that the number is in the results files or data but not in the paper.

| Number | Meaning | Slides | Source |
|---|---|---|---|
| 4,133 / 1,709 / 844 | Friday 17:00: usual pattern, ours, real | 2, 5, 6, 8, 10, 12, 20 | R `test/predictions.csv`, 2026-05-22, start 17 |
| 21 / 9 / 5 | the same in agents (÷ 200, up) | 2, 5, 8, 10, 12 | Figure 3, left panel; R |
| 88%, +65 points; 58 °F, −15 °F; 93% cloud; 86% | Friday's inputs | 2, 4, 8, 9, 11 | R, rebuilt with `src/recent.py` |
| 22.6% × 18,251 | usual share × recent volume | 10 | R, rebuilt with `src/recent.py` |
| 0.41 | 1,709 ÷ 4,133 | 8, 12 | R, computed |
| 3,800; 59 °F | Thursday 17:00 rentals; temperature at 21:00 | 4 | R `test/predictions.csv`; `data/recent_test_weather.csv` |
| 4, 7, 7, 5, 4, 4, 5, 5, 6, 8, 9, 9, 8, 6, 4 | our agents for Friday | 5 | Figure 3; R |
| 4,196 | same shift one week earlier | 8 | R `test/predictions.csv`, `Last week` |
| 280 / 1,631 | average miss of four shifts | 6 | R, computed from the table on the slide |
| 2,678 / 1,859 | Friday 17:00 with rain, then all weather | 20 | R `test/predictions.csv`, `+rain`, `+forecast` |
| 110 / 32 / 17 | agents off that day: usual pattern, linear, ours | 20 | Figure 3 (110, 17); R (32) |
| 30 / 19 | agents off on an average test day | 20 | Figure 3 caption |
| under 5% dropped calls | 2021 contract | 3 | Section 1 |
| 20.6 and 6.3 million (27 in total) | trips | 4 | Section 3.2 |
| 21,450 (about 21 thousand); 5,475; 365; 2,034 | rows, test shifts, test days, average shift | 7, 12 | Table 2 |
| 771 / 475 / 400 / 247 | test error | 7, 15, 16 | Table 3 |
| 340 | bar: 85% of 400 | 7, 15 | computed from the 60-rental bar, Section 6.2 |
| 0.12 / 0.36 | link with the departure from usual | 9 | Section 4, Figure 1c |
| 40% / 80%, half | rain effect | 9 | Section 4, Figure 1a |
| 400 trees | chosen in all four test seasons | 12 | Section 5.2 |
| 1.41 (−3.49 to 6.11) | first study | 13 | Section 1 |
| −9; 44 → 3 | fraction alone; "change" in development and test | 13 | Table 6 |
| 153 (122 to 186); 38%; 4 of 4 | main gain | 15 | Table 6, Section 7.1 |
| 0.76, "three quarters" | gain in agents per shift | 15 | Section 7.1 |
| 54% → 70% | shifts within one agent | 7, 15 | Table 3 |
| 96.8 / 96.4 / 97.1%; 10 (−10 to 33) | one-shift decision | 16, 25 | Table 4 |
| 83 / 36 / 8% | value of rain, other weather; gain without forecasts | 17 | Table 6, Section 7.1 |
| 369; −23 | no-forecast model; first grey bar | 17 | Table 3; Figure 4 |
| 308 / 333 / 274 | raw inputs, linear, forest | 18 | Table 3 |
| 15 (9 to 21); 27 (19 to 36); 12 of 12 | lead over the forest | 18 | Section 7.1 |
| 167 / 74 / 39 / 30 / 3 | scrambled groups | 19 | Section 8.1 |
| 3,885/1,652; 2,998/813; 3,021/850 | three worst days | 21 | Table 8 |
| 30, 28, 18 | largest errors, too high, 20 to 60% rain | 21, B1 | Section 8.2 |
| up to 24% | nurse staffing | 22 | Section 2 |
| 70 and 48 of 80 | Seoul check | 23 | Section 9 |
| 100 to 400; 33 to 39%; 25 | stress test | 23, B1 | Section 7.1 |
| 3.32 → 2.09, 37% | roster cost | B2 | Section 7.1 |
| 23 (17 to 30); 0.04; 241; 230 / 252 | input sets | B2 | Table 7, Section 7.2 |
| 15 (−1 to 31), at most 3 | "change" with one year or more | B2 | Section 8.1 |
| 230 → 229 | larger grid | B2 | Section 9 |
| 4,204 / 2,179 / 3,800 | Thursday 21 May, 17:00 | B2 | R `test/predictions.csv` |

## B6. Submission checklist

- [ ] Slides saved as `FinalProject_<TeamID>_presentation.pptx` or `.pdf`, next to `FinalProject_<TeamID>_report.pdf`, inside `FinalProject_<TeamID>.zip`. Wrong names cost 5 points on the report.
- [ ] Check on E3 whether the team ID is `G13` or `13`.
- [ ] Uploaded by **Monday 2026-12-28, 23:59**, by one member. Late files are not graded.
- [ ] Present **the submitted file**. No changes after the upload.
- [ ] Each member confirmed their name and their role on slide 24, and it matches the report.
- [ ] Real names appear only in the submitted slides and never in this public repository.
- [ ] Every number on the slides matches section B5.
- [ ] Every graphic is placed at full width, and its smallest text can be read from the back of a room.
- [ ] A PDF copy of the slides is on a USB stick and in a cloud folder.
- [ ] Timed run under 8:00.
