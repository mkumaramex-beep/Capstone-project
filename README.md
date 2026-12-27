# Capstone-project
Masai project- Airtel Care and Retention Desk
## Part C: Statistical analysis

### C-1. Hypothesis tests

- **T1:** H0: the mean closed-ticket resolution time is 24 hours; H1: it differs from 24. A one-sample t test compares one ticket population mean with a fixed target. We reject H0: the data indicate the average resolution time is above 24 hours.
- **T2:** H0: weekday and weekend tickets have equal mean resolution times; H1: the means differ. A two-sample t test fits two independent ticket groups. We fail to reject H0: this sample does not show a clear weekday/weekend difference.
- **T3:** H0: agents' mean hours_before minus hours_after is zero; H1: it differs from zero. A paired t test fits before/after measurements on the same 30 agents. We reject H0: agents' after values are lower on average.
- **T4:** H0: the four metro cities have equal mean resolution times; H1: at least one city mean differs. One-way ANOVA compares more than two group means at once. We reject H0: average resolution time differs across the four metro cities.
- **T5:** H0: ticket channel mix is independent of metro city; H1: channel mix depends on city. A chi-square independence test fits a city-by-channel count table. We reject H0: channel mix varies by city.

### C-2. Error-rate trade-off

At 40 tickets per study, the measured Type I error rate is 0.0685; at 160 it is 0.0555. At a true mean of 28 hours, power is 0.26 with 40 tickets and 0.8915 with 160. Moving from 40 to 160 costs 120 extra tickets to review per study, and raises measured power by 0.6315.

### C-3. Chart choices

- **City mean bars:** Care managers comparing metro service levels. Mean resolution time ranges from 23.5 to 30.1 hours across the four cities. Bars make city-to-city magnitude differences easy to compare, with a zero baseline.
- **Resolution histogram:** Care operations staff reviewing the ticket-time distribution. The median closed ticket takes 21.9 hours, while the histogram shows the longer tail. A histogram shows the shape, spread, and tail of a numeric measure.
- **Subscriber correlation heatmap:** Analysts checking relationships among subscriber measures. The matrix compares correlations across 11 numeric features. A heatmap makes strong positive and negative relationships visible across many feature pairs at once.

### C-4. Outlier review trade-off

Use the 1.5×IQR rule to route 160 unusually slow tickets for manual review. A stricter 3×IQR rule would review 34, reducing the workload by 126 but leaving those moderately slow flags out of the queue. A looser 1×IQR rule would review 254, adding 94 tickets to inspect and increasing workload.
