# Introduction

## Motivation {#sec:motivation}

Public-key cryptography deployed today rests on the presumed hardness of integer factorization and of the discrete logarithm problem. Shor's algorithm solves both in polynomial time on a sufficiently large fault-tolerant quantum computer (Shor, 1997). Whether and when such a machine will exist is uncertain, but the engineering estimates have moved in one direction. Resource estimates for factoring a 2048-bit RSA modulus fell from roughly twenty million noisy qubits and eight hours (Gidney & Ekerå, 2021) to fewer than one million noisy qubits and a runtime under one week (Gidney, 2025). Expert surveys of the arrival date remain wide and are updated annually (Mosca & Piani, 2024). In this paper, a *cryptographically relevant quantum computer* (CRQC) denotes a machine able to break the deployed public-key algorithms within a practically relevant time.

The threat to data is not confined to the period after a CRQC exists. An adversary may record encrypted traffic or copy encrypted archives today and decrypt them once the machine becomes available. This "harvest now, decrypt later" (HNDL) pattern converts a future capability into a present exposure for any data whose confidentiality requirement extends beyond the arrival date. The relevant quantity is therefore not the age of a system but the remaining confidentiality lifetime of the data it holds.

Mosca (2018) condensed this observation into a planning inequality. If $Y$ is the time during which data must remain confidential, $X$ the time needed to migrate the protecting mechanism to quantum-resistant algorithms, and $Z$ the time until a CRQC arrives, then an organization is exposed when $X + Y > Z$. The inequality is deliberately coarse. It treats the three quantities as scalars, treats the organization as a single unit, and says nothing about the order in which individual datasets or systems are to be migrated. Standardization has removed one obstacle: NIST published the first three post-quantum standards in 2024 (NIST, 2024a, 2024b, 2024c) and has proposed a deprecation and disallowance schedule for the quantum-vulnerable algorithms (Moody et al., 2024); the European coordinated implementation roadmap sets comparable milestones for the European Union (NIS Cooperation Group, 2025). What remains is a scheduling problem. A large organization must migrate many assets, each with its own data lifetime, effort, resource demand and dependencies, within a finite pool of engineering capacity, against a deadline that is itself a forecast.

That deadline is not stable. Two kinds of change can invalidate a migration plan after it has been made. The first is *cognitive*: new information changes the forecast of the CRQC arrival date, so the deadline moves while the work does not. The second is *operational*: a task takes longer than planned, a resource becomes unavailable, or a status changes, so the work moves while the deadline does not. The two kinds of change act on different parts of the problem, and a planner who treats them as one quantity loses the ability to say why a plan became infeasible.

When a change occurs, the planner must choose between keeping the existing plan and adjusting it as little as feasibility requires, or recomputing the remaining plan. Recomputation can recover lost margin, but it also moves task start times that other teams, suppliers and change-control processes have already committed to. The cost of that movement is the subject of the rescheduling-stability literature in manufacturing and project management (Wu et al., 1993; Vieira et al., 2003). Whether recomputation pays for itself depends on the instance, and in particular on how scarce resources are.

## Problem statement {#sec:problem}

The problem addressed in this paper is the following. A set of migration tasks is scheduled before an event. Each task protects data with a given lifetime, takes a given time, consumes one or two units of a shared resource, and may depend on other tasks. An event then occurs at a known time. It either shifts the forecast of the CRQC arrival or delays one task. Two responses are available: path A, which preserves the original plan and propagates the delay only where precedence or capacity forces it, and path B, which freezes the tasks already running and recomputes the remaining schedule. The question is how the two responses compare on a fixed set of outcome measures, namely makespan, the number of tasks that miss their deadlines, cumulative early-warning pressure, cumulative deadline violation, and three measures of how much the schedule moved.

The paper answers this question for a specific benchmark: a fixed twenty-task dependency graph, a single event per experiment, a shared capacity of three units in four experiments and two units in one. It does not answer it in general. The framing is deliberately narrow so that every statement in the paper can be traced to an executed experiment.

## Contributions {#sec:contributions}

The paper makes five contributions, each limited to the scope of the experiments reported.

1. **A state model that separates cognitive from operational change.** The state $S_t = (Z_t, X_t, R_t, G_t, Q_t, E_t)$ represents the CRQC forecast $Z_t$ as an absolute date, so that new information (which changes $Z_t$) and the passage of time (which changes only the remaining time $Z_{\mathrm{rem}}(t)$) are kept distinct.
2. **Two separate risk indicators.** An early-warning pressure $P_i(t)$ and a missed-deadline violation $V_i(t)$ are defined for each task and are never merged, because a task can be under pressure without having missed anything.
3. **A static baseline and a reservation-aware rescheduler.** The baseline combines topological ordering with earliest-deadline-first (EDF) priority under exclusive resources. The rescheduler freezes running tasks as reservations and re-solves the sub-problem of pending and ready tasks with a reservation-aware scheduler.
4. **Three stability metrics and a corrected no-reschedule reference path.** The order stability $S_{\mathrm{order}}$, the absolute stability $S_{\mathrm{absolute}}$ and the mean start deviation $D_{\mathrm{start}}$ are reported separately. The reference path for the no-rescheduling comparator was corrected during the campaign, and the correction is documented.
5. **A reproducible benchmark with an honest empirical record.** Five experiments are reported, including four in which rescheduling changed nothing and one in which it produced a tradeoff. Three measurement corrections made during the campaign are listed with their superseded and final values.

## Non-claims {#sec:nonclaims}

The following statements are explicitly *not* made.

- The paper does not claim that dynamic rescheduling improves performance in general. At capacity three it was neutral in all four configurations tested. At capacity two it produced a tradeoff, with lower cumulative pressure and violation but one additional missed task.
- The paper does not claim that EDF is responsible for the tradeoff observed in experiment D-010, nor that it is not. The independent contribution of EDF to that tradeoff remains unisolated. The operational explanation offered in Section 6.5 is resource scarcity, and it is an explanation of the schedule, not a decomposition of cause between the priority rule and the rescheduler.
- The paper does not claim optimality of either path. Both are heuristics, and no lower bound is computed.
- The paper does not make claims beyond the tested scope: twenty tasks, a fixed graph, a single event per experiment, resource requirements in $\{1, 2\}$, and the tested ranges of $Y$, $X$ and $Z$.
- The paper does not forecast the arrival of a CRQC and does not assess any cryptographic algorithm. $Z$ is an input.
- The paper does not use data from any real organization. All tasks are synthetic.

**Organization.** Section 2 positions the work against scheduling, rescheduling and post-quantum migration literature. Section 3 defines the state model and the risk indicators. Section 4 describes the scheduling architecture, the rescheduler and the stability metrics. Section 5 specifies the experimental design and Section 6 reports the results. Section 7 discusses them, including the measurement corrections made during the campaign. Section 8 states the limitations. Section 9 concludes, and Section 10 describes reproducibility and data availability. The project is archived under the digital object identifier 10.5281/zenodo.24949611.


# Related Work

This section positions the paper against three bodies of work: scheduling with deadlines and resource constraints, dynamic rescheduling and the measurement of schedule stability, and the literature on post-quantum migration. The intent is to say what each body of work establishes, what the present paper borrows from it, and where the present paper is silent.

## EDF and real-time scheduling foundations

Earliest-deadline-first scheduling assigns priority to the ready task whose absolute deadline is nearest. Liu and Layland (1973) analyzed it, together with rate-monotonic priorities, for periodic tasks on a single processor and showed that EDF can schedule any task set whose utilization does not exceed one, provided tasks are independent and preemptible. Dertouzos (1974) established that, among preemptive uniprocessor policies for independent tasks with deadlines, EDF is optimal in the sense that it finds a feasible schedule whenever one exists. Sha et al. (2004) review the subsequent development of real-time scheduling theory, including the extension to precedence constraints, shared resources and multiprocessors.

The optimality result does not carry over to the setting of this paper. Migration tasks are not preemptible in the model used here, they have precedence constraints, and they compete for a pool of resource units in which some tasks need two units simultaneously. Scheduling under precedence and resource constraints is computationally hard in general (Ullman, 1975; Garey & Johnson, 1979; Błażewicz et al., 1983), and list-scheduling heuristics are known to exhibit timing anomalies in which relaxing a constraint, for example by adding a processor or shortening a task, can lengthen the schedule (Graham, 1969). EDF is therefore used in this paper as a deterministic priority rule within a list-scheduling construction, not as an optimal policy. Its role is to give a reproducible static baseline, and the paper does not claim more for it.

The resource-constrained project scheduling problem (RCPSP) is the closest standard formulation. Surveys by Brucker et al. (1999) and Hartmann and Briskorn (2010) classify its variants and solution methods, and Kolisch (1996) and Kolisch and Hartmann (1999) compare the two main schedule-generation schemes: the serial scheme, which schedules one task at a time in a priority list, and the parallel scheme, which advances time and starts every eligible task that fits. The baseline in this paper is time-driven and priority-ordered, and therefore belongs to the family of parallel schemes, with deadline as the priority rule. The multi-unit resource demand $u_i \in \{1, 2\}$ places the model within the multi-unit renewable-resource variants of RCPSP.

## Dynamic rescheduling and schedule stability

A schedule computed before execution is a prediction. When execution deviates from it, the planner needs a reactive policy. The surveys by Vieira et al. (2003) and Ouelhadj and Petrovic (2009) organize the manufacturing literature on this question by the rescheduling environment, the trigger (periodic, event-driven or hybrid) and the strategy (right-shift or partial repair versus full recomputation). The project scheduling literature uses the terms predictive-reactive and proactive scheduling for the same distinction, and Herroelen and Leus (2005) review the approaches to scheduling under uncertainty, including stochastic, fuzzy, robust and reactive methods. Bidot et al. (2009) give a framework in which a baseline schedule is generated, simulated against a stochastic model of the environment, and repaired when the realized execution leaves it.

Two measures are repeatedly used to evaluate a reactive policy: the quality of the new schedule with respect to the original objective, and the *stability* of the new schedule with respect to the old one. Wu et al. (1993) studied one-machine rescheduling with efficiency and stability as joint criteria, and Abumaizar and Svestka (1997) examined rescheduling of job shops under random disruptions, including the repair of only the affected operations as an alternative to recomputing the whole schedule. Leon et al. (1994) discussed robustness measures for job shops, separating a schedule's tolerance to disturbance from its performance. A recurring theme of this literature is that the choice involves a tradeoff: recomputation can protect the objective at the price of moving jobs, and repair can preserve the plan at the price of the objective. The present paper is consistent with that theme. Its contribution is a small, fully specified benchmark in which the lesson can be examined for migration tasks, and in which it appears in one of the two capacity settings and not in the other.

Stability is not a single quantity. Some measures count tasks whose start time changed, some measure the magnitude of the change, and some measure whether the relative order of tasks was preserved. The last of these is a pairwise concordance measure. Kendall (1938) defined a rank correlation as the normalized difference between the numbers of concordant and discordant pairs, and the order-based stability used here, $S_{\mathrm{order}}$, is the fraction of comparable pairs whose order did not change. It is therefore closely related to a normalized count of discordant pairs, though it is defined on schedule start order, not on a ranking of items, and it takes values between zero and one. Because order, count and magnitude can diverge, the paper reports three measures separately (Section 4.4) and does not combine them.

## Quantum-safe migration

The migration literature can be divided into three groups. The first group concerns the threat itself: the quantum algorithms that break deployed public-key cryptography (Shor, 1997), the resource estimates for running them (Gidney & Ekerå, 2021; Gidney, 2025), and surveys of expert opinion on timing (Mosca & Piani, 2024). The second group concerns the replacement algorithms and the policy around them: the lattice-based key-encapsulation and signature standards and the stateless hash-based signature standard (NIST, 2024a, 2024b, 2024c), the proposed transition schedule (Moody et al., 2024), the European coordinated roadmap (NIS Cooperation Group, 2025), and the framework for repeatable quantum-safe migrations (ETSI, 2024). The third group concerns the planning of the migration itself.

Mosca (2018) is the common starting point of the third group. The inequality $X + Y > Z$ is a one-point test, and the later work extends it in several directions. Loebenberger et al. (2025) develop a formalization of cryptographic migration as a process, which separates the states of a cryptographic system from the actions that transform them. Shaw (2026) treats the cost of delay for post-quantum migration and puts classical risk and harvest-now-decrypt-later risk on one ordered list. Soto Macía (2026) proposes a risk index for prioritizing migration. Figueira et al. (2026) study prioritization in synthetic cryptographic inventories using machine learning and a quadratic unconstrained binary optimization formulation. Gupta (2026) addresses constraint-aware migration in a constructed energy-sector benchmark with temporal relational learning. Fall (2026) argues, from the perspective of protocol deployment, that support for a post-quantum algorithm is not the same as protection, which bears on how a completed task should be counted.

The work in this series is a distinct strand. Baladi (2026a) is concerned with the cost of hybrid post-quantum key exchange and with a crypto-agile architecture, Baladi (2026b) with separating certificate lifetime from data shelf-life in the inequality, and Baladi (2026c) with how stable a migration ranking is under joint temporal and operational uncertainty. The present paper (Baladi, 2026d) takes the step from ranking to scheduling. Rankings of assets are an input to a plan, but a plan must also respect precedence and shared capacity, and it must be executed over time while forecasts and operations change.

Two observations position this paper relative to the migration literature. First, much of the prioritization work above produces an ordering or a score for each asset; it does not specify how a schedule responds when an event occurs after the ordering has been adopted. The present paper addresses that response for a benchmark, and it uses the deadline $D_i = Z - Y_i$ as its priority rule, which is the schedule-level form of the Mosca inequality for a single task. Second, the literature uses $Z$ in different ways, as a point estimate, a distribution, or a scenario. This paper treats $Z$ as an absolute forecast date that can be revised, and keeps the effect of time passage separate from the effect of revision (Section 3.2).

## Gap and scope

The reviewed work establishes that EDF-like priority rules are natural for deadline-driven tasks, that scheduling with precedence and resource constraints is hard and anomaly-prone, that rescheduling policies trade stability for performance, and that migration planning needs more than a single inequality. It does not, to the knowledge of the author, supply a small reference benchmark in which a deadline-driven migration schedule is subjected to a single operational or cognitive event and the repaired and recomputed responses are compared with stability reported separately from performance. This statement is limited to the literature reviewed here, which is not exhaustive. The paper claims neither priority nor completeness. It provides one such benchmark, with its negative and neutral results reported alongside its tradeoff.


# System Model

The model is stated in the present tense. Time is discrete and measured in months, and all intervals are half-open, so that a task occupying the interval $[s, e)$ holds its resources from the start of month $s$ to the start of month $e$.

## State {#sec:state}

A migration instance consists of a set $\mathcal{T}$ of $n$ tasks. Each task $i \in \mathcal{T}$ protects a dataset or system whose confidentiality requirement extends $Y_i$ months beyond the moment at which the protecting mechanism is replaced, requires $X_i$ months of work, and occupies $u_i \in \{1, 2\}$ units of a shared resource while it runs. Precedence constraints form a directed acyclic graph: an edge $(j, i)$ means that task $i$ cannot start before task $j$ has completed. A capacity $C$ bounds the number of resource units in use at any month.

The state of the system at time $t$ is the tuple

$$S_t = (Z_t,\; X_t,\; R_t,\; G_t,\; Q_t,\; E_t), \tag{1}$$

whose components are the following.

- $Z_t$ is the forecast of the CRQC arrival, expressed as an **absolute date** on the planning calendar.
- $X_t = (X_i(t))_{i \in \mathcal{T}}$ is the vector of per-task remaining durations.
- $R_t$ is the set of available resources, here the capacity $C$ and the reservations held by running tasks.
- $G_t$ is the precedence graph.
- $Q_t = (q_i(t))_{i \in \mathcal{T}}$ is the vector of task statuses, with $q_i(t) \in \{\textsc{pending}, \textsc{ready}, \textsc{running}, \textsc{completed}\}$.
- $E_t$ is the collection of cumulative exposure indicators, namely the accumulated early-warning pressure and violation defined in Section 3.4.

A task is *pending* until all of its predecessors are completed, *ready* when its predecessors are completed and it has not started, *running* between its start and its end, and *completed* thereafter. Figure 1 summarizes the state, the two kinds of event that act on it and the quantities derived from it.

![Q-Migrate state $S_t = (Z_t, X_t, R_t, G_t, Q_t, E_t)$. Solid arrows: direct dependencies. Dashed arrows: derived quantities. Cognitive updates modify $Z_t$ only; operational events modify $X_t$, $R_t$, or $Q_t$; time passage reduces $Z_{\mathrm{rem}}$ without changing $Z_t$.](figures/Figure_01_System_Model.png){#fig:system width=100%}

As shown in Figure 1, the six components are not all affected by every event. The separation of the arrows is the content of the model: it states which component each kind of event is allowed to touch, and it is what allows the effect of an event to be attributed.

## Temporal model {#sec:temporal}

The forecast $Z_t$ is an absolute date. The *remaining time to the forecast arrival* is derived from it by subtracting the current time,

$$Z_{\mathrm{rem}}(t) = Z_t - t. \tag{2}$$

A frequent error is to model $Z$ as a remaining time; this makes cognitive updates and time passage indistinguishable. We separate them explicitly.

The consequences of the separation are concrete. Elapsed time changes $t$ and therefore $Z_{\mathrm{rem}}(t)$, but it leaves $Z_t$ unchanged: a month that passes without news brings the forecast arrival one month closer without revising the forecast. A cognitive update, by contrast, changes $Z_t$ itself. When the forecast is moved forward by ten months at time $t_0$, the absolute date becomes $Z_{t_0^+} = Z_{t_0} - 10$, and $Z_{\mathrm{rem}}$ drops by ten at that instant. If $Z$ were stored as a remaining duration, both mechanisms would appear as a decrease of the same quantity, and a planner inspecting a loss of margin could not tell whether the world had changed or merely a month had elapsed. The distinction matters operationally, because the appropriate response differs: a revised forecast can justify re-planning across the entire remaining portfolio, whereas time passage alone does not alter the plan relative to the deadline.

In the experiments of this paper, $Z$ is initially $96$ on the planning calendar, and the single cognitive event, in experiment D-008, shifts it to $86$ at the time of the event.

## Deadlines and margins {#sec:margins}

Each task has a deadline derived from the forecast and its data lifetime,

$$D_i = Z - Y_i. \tag{3}$$

This is the latest completion time at which the data protected by task $i$ is re-protected early enough that its confidentiality requirement of $Y_i$ months ends before the forecast arrival. It is the single-task form of the Mosca inequality: with migration completing at time $t_{\mathrm{finish}}$, exposure is avoided when $t_{\mathrm{finish}} + Y_i \le Z$.

The *margin* of task $i$ at time $t$ is the slack between the projected completion and the deadline,

$$M_i(t) = Z_{\mathrm{rem}}(t) - Y_i - X_i(t). \tag{4}$$

If task $i$ were started at time $t$ and run without interruption, it would finish at $t + X_i(t)$, and the margin would equal $D_i - (t + X_i(t))$, which is the right-hand side of Equation 4 after substitution of Equations 2 and 3. A positive margin is slack, a zero margin is a task that is exactly on time if started now, and a negative margin is a task that cannot meet its deadline even if started now.

Once a task has finished, its outcome is fixed by its actual finish time $t^{\mathrm{finish}}_i$, and the *final margin* is

$$M_{i,\mathrm{final}} = Z - t^{\mathrm{finish}}_i - Y_i. \tag{5}$$

A task is *missed* when $M_{i,\mathrm{final}} < 0$. The count of missed tasks over the twenty tasks of a schedule is the headline measure of schedule success used in Section 6.

The data lifetime $Y_i$ and the migration duration $X_i$ appear in Equation 4 with the roles they have in the single-task form of the Mosca inequality, but with the symbols assigned differently from the original: here $Y$ denotes the data lifetime and $X$ the migration time, so that $X$ is a quantity that operational events can change. Appendix A restates the notation.

## Two risk indicators {#sec:indicators}

Two quantities are derived from the margin. The *early-warning pressure*

$$P_i(t) = \max\bigl(0,\; M_{\mathrm{safe}} - M_i(t)\bigr) \tag{6}$$

is positive whenever the margin falls below a configured safety level $M_{\mathrm{safe}}$, and the *violation*

$$V_i(t) = \max\bigl(0,\; -M_i(t)\bigr) \tag{7}$$

is positive only when the margin is negative. Their relationship is $P_i(t) \ge V_i(t)$ whenever $M_{\mathrm{safe}} \ge 0$, so violation implies pressure but not the reverse.

The two indicators are kept separate, and this is a modeling decision, not a notational convenience. Early warning is not a missed deadline. A task with a small positive margin has met its deadline in the projected schedule and is nevertheless fragile, because any further delay on its path will push it over. A planner who monitors only violation learns of a problem after it has occurred, and a planner who monitors only pressure cannot distinguish an exposed asset from a merely tight one. Reporting them separately also makes the experiments in Section 6 interpretable: the cumulative values of the two indicators respond differently to a rescheduling decision, and in experiment D-010 they move in the same direction while the number of missed tasks moves in the opposite direction.

Cumulative pressure and cumulative violation are the accumulations of $P_i(t)$ and $V_i(t)$ over tasks and over the time steps of an executed schedule. They populate the exposure component $E_t$ of the state. The exact accumulation windows and the value of $M_{\mathrm{safe}}$ are fixed in the experiment configuration of the released code, and they are the same for the two comparators in every experiment.

## Events {#sec:events}

Two kinds of event act on the state.

A **NewInformationEvent** revises the forecast. It changes $Z_t$ by an amount $\Delta Z$ and changes nothing else. After the event, every deadline $D_i = Z - Y_i$ moves by the same amount, and every margin of a task that has not finished moves with it.

An **OperationalEvent** changes the execution of the plan. It may change the remaining duration of a task ($\Delta X$), the available resources ($\Delta R$), or the status of a task ($\Delta Q$). In the experiments reported here, the operational event is, in every experiment, an increase of the remaining duration of one task by four months, so that a task with duration $X$ has remaining duration $X + 4$ after the event.

The model also has a time-passage step, which advances $t$ and updates the remaining durations of running tasks, but which is not an event in the above sense because it carries no information. Figure 1 shows time passage entering the derived quantities and not the stored state.

## Decisions as a scheduling problem {#sec:decisions}

Given the state at the event time $t_e$, the planning problem is to determine start times $s_i \ge t_e$ for the pending and ready tasks, subject to the following constraints: no task starts before its predecessors complete; no more than $C$ resource units are in use in any month; tasks that are running at $t_e$ continue to run with their (possibly modified) remaining durations. The objective is not a single scalar. The outcome measures are the makespan, the number of missed tasks, the cumulative pressure, the cumulative violation, and the three stability metrics of Section 4.4. The paper does not combine them into a weighted objective, because the combination would require a choice of exchange rates that the experiments do not inform.


# Scheduling Architecture

The architecture has three parts: a static baseline that produces the plan before the event, two alternative responses to an event (a no-reschedule reference path and a rescheduler), and a set of metrics that compare the resulting schedules. Figure 2 shows the two response paths and the common comparison block.

## Static baseline {#sec:baseline}

The static baseline combines a topological ordering of the precedence graph with earliest-deadline-first priority under exclusive resources. It is deterministic: the same instance always yields the same schedule.

The baseline advances month by month. At each month, the tasks whose predecessors have all completed are examined in increasing order of deadline $D_i$ (Equation 3), with ties broken by task identifier. A task is started if its resource demand $u_i$ does not exceed the capacity that is not held by tasks already running; a task that does not fit is skipped and the next task in priority order is examined, so that a task needing two units does not block a later task needing one when only one unit is free. A started task holds its $u_i$ units exclusively for $X_i$ months. The procedure ends when all tasks are scheduled. Resources are exclusive in the sense that a unit held by one task is unavailable to every other task for the duration of the hold.

The construction is a priority-driven, time-advancing list scheduler, and the deadline plays the role of the priority index. Because $D_i = Z - Y_i$ decreases as $Y_i$ grows, tasks that protect data with a long lifetime have early deadlines and are examined first. This is the intended behavior: data that must stay confidential for a long time becomes exposed first if migration is late.

![Two execution paths after an event at time $t$. Path A preserves the original plan; path B freezes RUNNING tasks as reservations and re-solves the PENDING/READY sub-problem. Both paths converge to a common comparison block.](figures/Figure_02_Architecture.png){#fig:arch width=95%}

As Figure 2 shows, the baseline schedule is the common starting point. The event occurs at a time $t$ after the baseline has been constructed, and the two paths differ only in how they respond.

## Scheduling with reservations {#sec:reservations}

The function `schedule_with_reservations` extends the baseline to a setting in which part of the capacity is already committed. A *reservation* is a triple

$$\mathcal{R}_j = (s_j,\; e_j,\; u_j), \tag{8}$$

where $s_j$ and $e_j$ are the start and end of the committed interval and $u_j$ is the number of units held. The interval is half-open, $[s_j, e_j)$, so that a unit held by a reservation is free again at month $e_j$ and can be taken by a task starting in that month. At any month $t$, the capacity available to newly scheduled tasks is

$$C(t) = C - \sum_{j:\; s_j \le t < e_j} u_j \;-\; \sum_{i \in \mathcal{S}:\; s_i \le t < s_i + X_i} u_i, \tag{9}$$

where $\mathcal{S}$ is the set of tasks already placed by the scheduler in the current pass. The scheduler advances in an event-driven manner: the clock moves to the next time at which the available capacity can change, which is the completion of a placed task or the start or end of a reservation, and at each such time it examines the ready tasks in EDF order exactly as the static baseline does. The only difference between the baseline and the reservation-aware scheduler is the term for reservations in Equation 9.

The reservation interface is what allows the rescheduler to leave running tasks untouched. A running task is converted into a reservation with its start time, its projected end time and its unit demand, and the scheduler then treats that reservation as an immovable commitment.

## Rescheduler {#sec:rescheduler}

The rescheduler of version 0.1 is deliberately simple. At an event at time $t_e$ it performs the following steps.

1. **Freeze.** Every task with status RUNNING at $t_e$ is frozen. It is converted into a reservation $\mathcal{R}_j = (s_j, e_j, u_j)$, where $e_j$ reflects the task's remaining duration $X_{\mathrm{remaining}}$ after the event. Completed tasks are left as they are.
2. **Select.** The sub-problem consists of the PENDING and READY tasks only. Their precedence relations among themselves are retained, and their relations to completed or frozen tasks are expressed through the completion times of those tasks.
3. **Re-solve.** `schedule_with_reservations` is invoked on the sub-problem with the reservations of step 1. Each pending or ready task is scheduled from its **remaining** duration $X_{\mathrm{remaining}}$, not its initial duration $X_{\mathrm{initial}}$. The distinction is not cosmetic: a measurement error in an early version used the initial duration for this purpose, which erased the effect of a delay (Section 7.3).
4. **Merge.** The frozen tasks and the newly scheduled tasks are merged with the completed tasks into a single schedule, referred to as schedule B.

Two design choices of version 0.1 are stated because they limit the scope of the results. First, running tasks are never interrupted or moved; the rescheduler can only change tasks that have not started. Second, the rescheduler has **no interruption threshold** and no trigger rule: it is invoked at every event, and the paper does not study when a rescheduler should be invoked or whether it should be skipped when the expected benefit is small.

## Stability metrics {#sec:metrics}

Three metrics describe how much the new schedule differs from the old one. They are computed between the baseline schedule (the plan before the event) and each response schedule, and they are reported separately.

Let a pair of tasks be *comparable* if its relative start order is defined in both schedules, and let $N_{\mathrm{comparable}}$ denote the number of such pairs. Let $N_{\mathrm{reordered}}$ be the number of comparable pairs whose relative start order differs between the schedules. The *order stability* is

$$S_{\mathrm{order}} = 1 - \frac{N_{\mathrm{reordered}}}{N_{\mathrm{comparable}}}. \tag{10}$$

It equals one when the order of starts is preserved and decreases as the ordering is disturbed. With twenty tasks there are $\binom{20}{2} = 190$ pairs of tasks in total.

Let a task be comparable if it appears in both schedules, and let $N_{\mathrm{changed\_start}}$ be the number of comparable tasks whose start time differs between the schedules by more than a configured tolerance. The *absolute stability* is

$$S_{\mathrm{absolute}} = 1 - \frac{N_{\mathrm{changed\_start}}}{N_{\mathrm{comparable}}}, \tag{11}$$

where, in this equation, $N_{\mathrm{comparable}}$ counts tasks. The absolute stability equals one when no start time changed beyond the tolerance. Finally, the *mean start deviation* is

$$D_{\mathrm{start}} = \frac{1}{|\mathcal{K}|} \sum_{i \in \mathcal{K}} \bigl| s_i^{\mathrm{new}} - s_i^{\mathrm{old}} \bigr|, \tag{12}$$

where $\mathcal{K}$ is the set of comparable tasks. It is measured in months and equals zero when no start time changed.

The three metrics answer different questions. $S_{\mathrm{order}}$ asks whether the sequence in which tasks begin was preserved, which matters to teams that depend on handoffs. $S_{\mathrm{absolute}}$ asks how many tasks must be told that their start date changed, and the tolerance controls how small a shift counts as a change. $D_{\mathrm{start}}$ asks how far, on average, start dates moved. A schedule can shift every task by the same amount, which leaves $S_{\mathrm{order}}$ at one while $S_{\mathrm{absolute}}$ drops to zero and $D_{\mathrm{start}}$ equals the shift. Conversely, a single task can move by a large amount and reverse a number of pairs, which lowers $S_{\mathrm{order}}$ and raises $D_{\mathrm{start}}$ on average only slightly. The metrics are not combined into an index, because a combination would require weights that nothing in the experiments determines.

When the two schedules are identical, as in four of the five experiments, the three metrics take their extreme values: $S_{\mathrm{order}} = 1$, $S_{\mathrm{absolute}} = 1$ and $D_{\mathrm{start}} = 0$. The metrics are therefore informative primarily when the response schedules differ from one another.

## No-reschedule reference path (corrected) {#sec:noresched}

The comparator of the rescheduler is path A, which preserves the original plan. It is computed from the baseline schedule by the following algorithm, in which the target task is the task affected by the operational event and $X_{\mathrm{remaining}}$ is its remaining duration after the event.

1. The target task keeps its start time, and its new end time is $\mathrm{start\_time} + X_{\mathrm{remaining}}$.
2. Descendants of the target task start at $\max(\text{original start},\; \text{target new end})$.
3. All other tasks start at $\max(\text{original start},\; \text{latest predecessor end})$.
4. Resource conflicts are resolved by pushing the conflicting task to the earliest feasible slot. No task is pulled earlier than its original start.
5. Before the schedule is returned, precedence and capacity are verified.

Step 4 is the only place where the capacity constraint enters. The path therefore propagates a delay only where precedence or capacity forces it, and it never exploits freed capacity by moving a task forward. This property is what makes it a *plan-preserving* reference, and it is also what distinguishes it from the rescheduler, which may start a pending task earlier than in the original plan if the re-solved sub-problem allows it.

The reference path was corrected during the campaign. An earlier implementation pushed every task whose start time was at or after the old end time of the target, regardless of whether the task depended on the target or competed with it for resources. That version overstated the cost of not rescheduling and produced a spurious advantage for path B in the first experiment. The correction, recorded as D-006-fix, restored the algorithm above. Section 7.3 lists the superseded and final values.


# Experimental Design

The experiments were designed to answer one question: when a single event disturbs a deadline-driven migration plan, how do the plan-preserving response (path A) and the rescheduling response (path B) compare, and does the answer depend on how scarce the shared resource is? Everything in this section is a specification of what was run. The experiments are in the past tense.

## Reference scenario {#sec:reference}

The reference scenario consists of twenty synthetic migration tasks arranged in a fixed precedence graph (Figure 3). The graph has thirteen edges. Sixteen of the twenty tasks belong to three connected components, and four tasks (E2, F2, I1 and J1) are connected to no other task. The components are one containing A1, B1, B2 and C2, one containing A2 and D1, and one containing the chain C1, E1, G1, H2, J2 together with D2, F1, G2, H1 and I2. The full task table is given in Appendix B and the edge list in Appendix C.

![Reference 20-task DAG. Nodes are tasks; edges are hard precedence constraints (predecessor to successor). The critical path C1 $\to$ E1 $\to$ G1 $\to$ H2 $\to$ J2 is highlighted separately in Figure 7.](figures/Figure_03_Reference_DAG.png){#fig:dag width=90%}

The task parameters were fixed in advance and were not tuned to produce any particular result. Data lifetimes $Y_i$ lie between 8 and 60 months, migration durations $X_i$ between 2 and 8 months, and resource demands $u_i$ are either one or two units. The CRQC forecast is $Z = 96$. In the reference scenario, a single operational event delays task C1 by four months at time $t = 10$, so that the remaining duration of C1 changes from 2 to 6. As Figure 3 shows, C1 is a root of the largest component and is the first element of the critical path, so a delay of C1 is a delay on the path that binds the makespan.

The tasks in Figure 3 are shaded by resource demand. Tasks with $u_i = 2$ (B2, D1, F2, H2) require two units simultaneously. In a pool of capacity three, such a task can start whenever at most one unit is in use, but in a pool of capacity two it can start only when the pool is empty. This difference, which is elementary, is the structural reason for the contrast between the two capacity settings reported in Section 6.

All tasks are synthetic. No real asset inventory, certificate chain or organization is represented, and the parameters are not intended to describe any real portfolio.

## Scenarios {#sec:scenarios}

Five experiments were run. Four use a capacity of $C = 3$ and one uses $C = 2$. Table 1 lists them. In the table, "orig" denotes the data lifetimes of Appendix B and "x2" denotes the same lifetimes multiplied by two. Doubling the lifetimes tightens every deadline by $Y_i$ months, which creates a portfolio in which many tasks are at risk, so that the experiments cover both a comfortable and a stressed regime.

Table: Experimental scenarios. Each experiment applies one event to the reference task set.

| Experiment | Event          | Y    | Z  | C |
|------------|----------------|------|----|---|
| D-006-R    | C1 +4          | orig | 96 | 3 |
| D-007      | B1 +4          | orig | 96 | 3 |
| D-008      | C1 +4, Z-10    | orig | 86 | 3 |
| D-009      | C1 +4          | x2   | 96 | 3 |
| D-010      | C1 +4          | x2   | 96 | 2 |

The experiments have distinct roles.

- **D-006-R** is the reference experiment: a delay of a task on the critical path under the original lifetimes and capacity three. The suffix R marks the rerun after the correction of the no-reschedule reference path (Section 7.3).
- **D-007** delays B1, which lies on a branch (A1, B1, C2) that is not the critical path. It tests whether the neutrality seen in D-006-R depends on the delayed task being on the critical path.
- **D-008** combines the operational delay of C1 with a cognitive event, a shift of the forecast from 96 to 86. It tests the interaction of the two kinds of event, which the state model of Section 3 keeps separate.
- **D-009** doubles every data lifetime while keeping capacity at three, so that many deadlines are tight or already infeasible. It tests whether a stressed portfolio changes the comparison.
- **D-010** keeps the doubled lifetimes and reduces the capacity to two. It is the only experiment in which resources are scarce enough to force an ordering decision.

A reading of Table 1 shows that D-009 and D-010 differ in one parameter only, the capacity, so that any difference in outcome between them is attributable to the capacity within the tested setting. Similarly, D-006-R and D-009 differ in the lifetime scaling only, and D-006-R and D-008 differ in the forecast only.

A consequence of the doubling should be noted. In the x2 experiments, the data lifetimes of I1, I2, J1 and J2 become 100, 104, 110 and 120 months, which exceed $Z = 96$. Their deadlines $D_i = Z - Y_i$ are therefore negative, and these four tasks cannot meet them under any schedule. A positive number of missed tasks in D-009 and D-010 is thus a property of the instance, not of the scheduler. This is the reason the absolute number of missed tasks is not the informative quantity in those experiments; the informative quantity is the difference between the two paths.

## Measured quantities {#sec:measured}

For each experiment and each path, the following quantities were recorded.

- The **makespan**, the completion time of the last task.
- The number of **missed tasks**, that is, tasks with $M_{i,\mathrm{final}} < 0$, out of twenty.
- The **cumulative pressure**, the accumulation of $P_i(t)$ over tasks and time steps.
- The **cumulative violation**, the accumulation of $V_i(t)$ over tasks and time steps.
- A **per-task breakdown** of the outcome.
- The three stability metrics $S_{\mathrm{order}}$, $S_{\mathrm{absolute}}$ and $D_{\mathrm{start}}$ between the two paths, whenever the two schedules are compared.

For D-010, a month-by-month resource-occupancy trace for path B was also produced, together with a list of the tasks that occupied resources while F2 was waiting (Section 6.5).

## Comparators {#sec:comparators}

The two comparators are the following.

- **A, no rescheduling (corrected).** The original plan is preserved and the delay is propagated only where precedence or capacity forces it, by the algorithm of Section 4.5.
- **B, rescheduling with reservations.** Tasks that are running at the event time are frozen as reservations, and the pending and ready tasks are re-solved from their remaining durations by `schedule_with_reservations` (Sections 4.2 and 4.3).

Both comparators start from the same baseline schedule and receive the same event. Each experiment is a single deterministic run: there is no randomness in the scheduler, the instance or the event, and therefore no sampling error to report. The consequence is that every number reported in Section 6 is exact for the instance and carries no confidence interval. The corresponding limitation is that no statement is made about instances other than the one studied (Section 8).


# Results

All values in this section are the values computed by the executed pipeline. Where two paths gave identical schedules, one set of values is reported and the identity is stated. The experiments are presented in the order of Table 1, from the reference experiment to the scarce-resource experiment, and each one is followed by a short reading of what it does and does not show.

## D-006-R: delay of C1, original lifetimes, capacity 3 {#sec:d006}

In D-006-R, a delay of four months was applied to C1, which lies on the critical path, with the original data lifetimes and a capacity of three. Path B reproduced path A exactly. The two schedules coincide task by task, so that the rescheduler neither moved a start time nor changed an order. Table 2 gives the values and Figure 4 shows the resulting schedule.

Table: D-006-R outcome (B = A).

| Quantity                    | A = B |
|-----------------------------|-------|
| Makespan (months)           | 43    |
| Missed tasks                | 1 / 20 |
| Cumulative pressure         | 323   |
| Cumulative violation        | 77    |
| $S_{\mathrm{order}}$        | 1.0   |
| $S_{\mathrm{absolute}}$     | 1.0   |
| $D_{\mathrm{start}}$        | 0     |

![Gantt chart for D-006-R. Scenarios A and B superimpose exactly ($S_{\mathrm{order}} = 1.0$, $S_{\mathrm{absolute}} = 1.0$, $D_{\mathrm{start}} = 0$). Makespan 43 months.](figures/Figure_04_Gantt_D006R.png){#fig:gantt width=96%}

The Gantt chart in Figure 4 displays the schedule that both paths produced. The delayed task C1 occupies six months, shown hatched. The single missed task is the terminal task J2. With a final time of 43 months, the data lifetime of 60 months and $Z = 96$, its final margin by Equation 5 is $96 - 43 - 60 = -7$, so it is the only task with a negative final margin; all other tasks finish with a nonnegative margin. The deadlines of the tasks that finish earliest are far from the schedule, which is why the chart shows deadline markers only for the tasks whose deadline falls within the displayed horizon.

What D-006-R shows is that, for this instance and capacity, recomputation from the remaining durations led to the same schedule as the plan-preserving response. It does not show that a rescheduler cannot help; it shows that there was nothing for it to change.

## D-007: delay of B1 (non-critical), original lifetimes, capacity 3 {#sec:d007}

In D-007, the delayed task was B1, which is not on the critical path. Path B again reproduced path A.

Table: D-007 outcome (B = A).

| Quantity                    | A = B |
|-----------------------------|-------|
| Makespan (months)           | 42    |
| Missed tasks                | 1 / 20 |
| Cumulative pressure         | 297   |
| Cumulative violation        | 63    |
| $S_{\mathrm{order}}$        | 1.0   |
| $S_{\mathrm{absolute}}$     | 1.0   |
| $D_{\mathrm{start}}$        | 0     |

The makespan is one month shorter than in D-006-R (42 against 43), as expected when the delayed task is not on the path that binds the makespan, and the cumulative pressure and violation are correspondingly smaller (297 against 323 and 63 against 77). The comparison of D-007 with D-006-R shows that neutrality did not depend on the delayed task being critical.

## D-008: combined event, original lifetimes, capacity 3 {#sec:d008}

D-008 combined the delay of C1 by four months with a revision of the forecast, $Z$ reduced by ten so that $Z = 86$. Path B again equaled path A.

Table: D-008 outcome (B = A).

| Quantity                    | A = B |
|-----------------------------|-------|
| Makespan (months)           | 43    |
| Missed tasks                | 1 / 20 |
| Cumulative pressure         | 630   |
| Cumulative violation        | 249   |

The forecast revision changes the deadlines of all tasks by the same amount but does not change the order in which the EDF priority ranks them, because every deadline $D_i = Z - Y_i$ moves by the same amount. The schedule is therefore unchanged by the revision, while the accumulated indicators increase sharply, from 323 to 630 for pressure and from 77 to 249 for violation relative to D-006-R. The makespan, 43 months, is the same as in D-006-R. This is the behavior that the state model of Section 3 predicts: a cognitive event changes the margins without changing the work, and the effect appears in the risk indicators and not in the schedule. The count of missed tasks stays at one.

## D-009: delay of C1, doubled lifetimes, capacity 3 {#sec:d009}

In D-009, every data lifetime was doubled. The comparison again gave B equal to A, so that the stressed portfolio did not by itself induce a difference between the two paths.

Table: D-009 outcome (B = A).

| Quantity                    | A = B |
|-----------------------------|-------|
| Makespan (months)           | 43    |
| Missed tasks                | 6 / 20 |
| Cumulative pressure         | 3478  |
| Cumulative violation        | 2518  |

The makespan is unchanged from D-006-R, which is expected, because the doubling of the lifetimes changes deadlines and not durations or resource demands. The six missed tasks include the four whose deadlines are negative by construction (I1, I2, J1 and J2; Section 5.2), and the other two are G1 and H2, whose doubled lifetimes of 70 and 90 months give deadlines of 26 and 6. The cumulative indicators are an order of magnitude above those of D-006-R, which reflects the number of tasks at risk and the time over which they stay at risk.

D-009 is the control for D-010. It has the same lifetimes and the same event as D-010 but a capacity of three. Because B equals A in D-009, the difference found in D-010 cannot be attributed to the doubling of the lifetimes alone.

## D-010: delay of C1, doubled lifetimes, capacity 2 {#sec:d010}

In D-010, the capacity was reduced from three to two, and the two paths diverged. Path B differed from path A, and the difference took the form of a tradeoff. Table 6 gives the outcome of the two paths.

Table: D-010 outcome (B $\neq$ A).

| Quantity                    | A      | B      |
|-----------------------------|--------|--------|
| Makespan (months)           | 61     | 61     |
| Missed tasks                | 6      | 7      |
| Cumulative pressure         | 4752   | 4582   |
| Cumulative violation        | 3345   | 3023   |

The makespan was unchanged at 61 months. The number of missed tasks rose from 6 to 7, while cumulative pressure fell from 4752 to 4582 (a reduction of 170) and cumulative violation fell from 3345 to 3023 (a reduction of 322). Path B therefore had lower accumulated risk and one additional missed task. The six tasks missed under path A were also missed under path B. The additional missed task was F2.

**The F2 task.** F2 requires two resource units simultaneously and has an original data lifetime of 32 months, which becomes 64 months under the doubling. In path A it ran in the interval $[20, 24)$, and in path B it ran in $[45, 49)$. By Equation 5, its final margins are

$$M_{\mathrm{F2,final}}^{A} = 96 - 24 - 64 = +8, \qquad M_{\mathrm{F2,final}}^{B} = 96 - 49 - 64 = -17. \tag{13}$$

F2 therefore met its deadline in path A with a margin of eight months and missed it in path B by seventeen months. The delay of its start by twenty-five months is the source of the additional missed task.

**The resource trace.** Figure 5 shows the resource occupancy in path B from $t = 18$ to $t = 49$, the period in which F2 was waiting and then ran. No window with two free units existed anywhere in the interval $[18, 45)$. Over those 27 months, the pool was fully used (2/2 units) in 19 months and half used (1/2 units) in 8 months, and in no month was it empty (0/2 units). Because F2 needs both units at once, it could not start in any of these months, and it started at $t = 45$, the first month at which both units were free.

![Resource occupancy in scenario B (CAPACITY=2, Yx2) from t=18 to t=49. F2 requires 2 simultaneous units. No 2-unit window exists before t=45 (19 months at 2/2, 8 months at 1/2). F2 runs [20,24] in A and [45,49] in B; $M_{\mathrm{final}}$ +8 $\to$ -17.](figures/Figure_05_Resource_Trace_D010.png){#fig:trace width=100%}

The arithmetic of the trace is consistent. A month at 2/2 contributes two units in use and a month at 1/2 contributes one, so that the 27 months carry $19 \times 2 + 8 \times 1 = 46$ unit-months of occupancy.

**Occupants during the wait.** The tasks that held resources while F2 was waiting are listed in Table 7, together with the number of months in the waiting interval in which each of them was running.

Table: Tasks that occupied resources during F2's wait in path B, with the number of months each was running within $[18, 45)$.

| Task | Months running | Units held |
|------|----------------|------------|
| G1   | 8              | 1          |
| J2   | 8              | 1          |
| E1   | 5              | 1          |
| A2   | 4              | 1          |
| A1   | 4              | 1          |
| C2   | 4              | 1          |
| H2   | 4              | 2          |
| B1   | 3              | 1          |
| C1   | 2              | 1          |

The nine tasks account for 42 task-months. H2 holds two units, so the same occupancy corresponds to $42 + 4 = 46$ unit-months, which agrees with the figure computed from the trace. No single task blocked F2. The block was produced by a sequence of one-unit tasks that overlapped so that the pool never fell below one occupied unit, punctuated by H2, which occupied both units. In the months in which the pool was at 1/2, the free unit was insufficient for F2.

**Interpretation.** The tradeoff is operationally explained by resource scarcity. Under a capacity of two, a task with a two-unit demand needs the pool to be empty, and path B, which re-solved the remaining tasks in deadline order from the remaining durations, kept the pool busy with tasks of earlier deadlines. Path A, which preserved the original plan, kept F2 near its original position. The paper does not claim that EDF is the cause of F2's displacement; the independent contribution of EDF to the tradeoff remains unisolated, because the experiment did not vary the priority rule while holding the rescheduler fixed. The statement above is a description of the schedule, not an attribution.

The stability metrics for the two D-010 schedules are not part of the set of values reported in this paper, and none is claimed. The schedules differ, and the displacement of F2 by twenty-five months is the largest single change between them.

## Cross-experiment summary {#sec:summary}

Table 8 collects the five experiments. The columns "A" and "B" give the values of the two paths, and the last column is the makespan, which was the same for both paths in every experiment.

Table: Cross-experiment summary. Missed = number of missed tasks out of 20; Press = cumulative pressure; Viol = cumulative violation.

| Exp     | Missed A | Missed B | Press A | Press B | Viol A | Viol B | Makespan |
|---------|----------|----------|---------|---------|--------|--------|----------|
| D-006-R | 1        | 1        | 323     | 323     | 77     | 77     | 43       |
| D-007   | 1        | 1        | 297     | 297     | 63     | 63     | 42       |
| D-008   | 1        | 1        | 630     | 630     | 249    | 249    | 43       |
| D-009   | 6        | 6        | 3478    | 3478    | 2518   | 2518   | 43       |
| D-010   | 6        | 7        | 4752    | 4582    | 3345   | 3023   | 61       |

Figure 6 plots the same data in three panels, one for each quantity, because the quantities have different units and scales.

![Cross-experiment comparison. At CAPACITY=3 (D-006-R..D-009), A and B coincide. At CAPACITY=2 (D-010), B shows lower pressure and violation but one additional missed task. Panels separated because the quantities have different units and scales.](figures/Figure_06_Cross_Experiment.png){#fig:cross width=96%}

Three readings follow from Table 8 and Figure 6.

First, at capacity three, A and B coincide in all four experiments, across a critical-path delay, a non-critical delay, a combined cognitive and operational event, and a stressed portfolio. Dynamic rescheduling was neutral in each configuration tested.

Second, at capacity two, dynamic rescheduling became active and produced a tradeoff. The accumulated risk indicators decreased, by 170 for pressure and 322 for violation, and the number of missed tasks increased by one, with the makespan unchanged.

Third, the two capacity settings differ in nothing else between D-009 and D-010. The change in behavior is therefore associated with the reduction of capacity in the tested setting. This statement concerns the pair of experiments, and it is not a statement about a threshold or a trend in capacity, because only two capacity values were tested.


# Discussion

## Why rescheduling is neutral at capacity three {#sec:neutral}

At capacity three, the baseline schedule already fits the resource pool with room to spare. Most tasks need one unit, a few need two, and a pool of three admits a two-unit task alongside one other running task. When C1 or B1 is delayed, the plan-preserving path A propagates the delay along the successors of the delayed task and resolves the few resource conflicts that the later start creates. The rescheduler of path B, which re-solves the pending and ready tasks in deadline order, arrives at the same starts, because the deadline order that produced the baseline is the order that the re-solve reproduces, and no task has a reason to move earlier or later than path A placed it. The two paths are different procedures that, on this instance, have the same fixed point.

The makespan of the reference experiment is governed by the critical path C1 $\to$ E1 $\to$ G1 $\to$ H2 $\to$ J2 (Figure 7). A delay of C1 lengthens that path directly, and neither response can shorten it, because the successors of C1 cannot start before C1 ends. A delay of B1 lengthens a branch with slack, which explains why the makespan of D-007 (42) is shorter than that of D-006-R (43) and why neither path is able to recover the difference: nothing on that branch binds.

![Critical path C1 $\to$ E1 $\to$ G1 $\to$ H2 $\to$ J2 (bold). Alternative branch G2 $\to$ H1 $\to$ I2 $\to$ J2 finishes earlier and does not bind makespan.](figures/Figure_07_Critical_Path.png){#fig:critical width=88%}

Figure 7 displays the critical path in bold and the alternative branch that ends in the same terminal task. The alternative branch finishes earlier and therefore leaves slack that a rescheduler could in principle exploit, but exploiting it does not change the makespan, since the makespan is determined by the other predecessor of J2. The combined event of D-008 and the stressed portfolio of D-009 belong to the same pattern. Neither changes the order in which the EDF rule examines tasks, because a change of $Z$ shifts every deadline by the same amount, and doubling every lifetime preserves the relative order of the deadlines. Where the order of examination is unchanged and capacity does not bind, the two procedures coincide.

This explanation is an account of the experiments, and it does not amount to a proof. It predicts that neutrality should persist across other single events at capacity three on this graph, and it predicts that it should fail in settings in which the delay changes the order in which tasks compete for capacity. The first prediction is supported by the four experiments. The second is tested by D-010 only, and it is therefore supported by a single instance.

## Why rescheduling becomes active at capacity two {#sec:active}

At capacity two, scarcity forces ordering. A task that needs two units cannot start while any other task is running, and the pool is rarely empty because many one-unit tasks are eligible at the same time. A schedule at this capacity is a sequence of decisions about which tasks occupy the pool, and the position of a two-unit task depends on gaps in that sequence. Such gaps are fragile. A change in the start time of any one-unit task can close a gap, and a task that needs a gap of a given length is then displaced until a later gap opens. This is the mechanism visible in Figure 5: the pool was used at full or half capacity for 27 consecutive months, and F2 started at the first month at which it was empty.

Path A preserved the original plan, so F2 kept its original position as far as capacity allowed. Path B re-solved the pending and ready tasks in deadline order and, in doing so, filled the pool with tasks whose deadlines were earlier than that of F2. It reduced the accumulated risk by serving those tasks sooner, and it paid for the reduction with the displacement of F2. The harm was redistributed and not eliminated: the pressure and violation accumulated by the tasks that were served earlier fell by 170 and 322, while one task moved from meeting its deadline with eight months of margin to missing it by seventeen.

The experiment also shows a structural fact about the benchmark. Multi-unit tasks need synchronized windows, and synchronized windows are what a priority-driven list scheduler is least able to guarantee. A task with a large demand and a late deadline in the priority order is exactly the kind of task that will be postponed. The behavior is consistent with the timing anomalies of list scheduling documented by Graham (1969) and with the general difficulty of resource-constrained scheduling (Błażewicz et al., 1983; Brucker et al., 1999), and it should be read as an instance of that difficulty, not as a defect specific to the rescheduler.

The independent contribution of EDF to this tradeoff remains unisolated. Three ingredients were present together in D-010: the EDF priority rule, the reservation mechanism that freezes running tasks, and the use of remaining durations. The experiment changed the capacity and the path, and it did not change the priority rule. Running B with a different priority rule, or A with a deadline-ordered repair, would be required to separate the contribution of the rule from that of the reservation mechanism, and neither was run.

## Measurement corrections during the campaign {#sec:corrections}

Three measurement errors were found and corrected during the campaign, and the corrections are part of the empirical record. Table 9 lists them with the intermediate values that were superseded and the final values that are reported in this paper.

Table: Measurement corrections during the campaign.

| Correction | Bug | Affected path | Intermediate (superseded) | Final (frozen) |
|-----------|----------------------------|-------|-------------------------------|---------------|
| D-006-fix | apply_c1_delay_no_reschedule pushed every task with start >= target_end_old | A | D-006 orig: B reported 3-month makespan advantage, 3-month J2 margin advantage | D-006-R: B = A |
| D-007-fix | rescheduler used X_initial instead of X_remaining | B | D-006-R intermediate: C1 duration 2 (delay erased) | C1 duration 6 |
| D-010-fix | _prepare_schedule_state used full duration instead of remaining | A and B | D-009 intermediate: B pressure -80, violation -56 (spurious) | D-009 final: B = A (diff 0) |

The three errors have a common structure. In each, a quantity that should have been the *remaining* duration or the *affected* set of tasks was replaced by a larger or smaller one, and the effect was a difference between A and B that did not exist. In the first, path A was penalized for a delay that did not apply to most tasks, which produced an apparent advantage for B. In the second, path B ignored the delay it was supposed to respond to. In the third, both paths used the full duration of tasks that were already partly executed, which produced an apparent reduction of pressure and violation under B.

Two observations follow. First, all three errors produced spurious differences between the paths, and the corrected experiments show fewer differences, not more: four of the five final experiments show none. A benchmark that reports every difference without inspection would have reported an advantage for rescheduling at capacity three that the corrected implementation does not support. Second, the corrections are documented in the decision log (Section 10). The existence of three errors in a code base of this size is a reason for caution in applying the numbers beyond the stated scope, and it is also a reason for the paper to record them.

## What the tradeoff means {#sec:meaning}

The result at capacity two is a policy choice, not a measurement. Path B lowered cumulative pressure and cumulative violation and raised the number of missed tasks by one. Whether that is an improvement depends on which of the two objectives matters more to the organization. If a missed deadline is a discrete failure with a consequence of its own, for example a regulatory breach for one asset, the count of missed tasks is the relevant measure and path A is preferable in this instance. If the consequence is proportional to how far past its deadline the portfolio runs, cumulative violation is the relevant measure and path B is preferable.

The two objectives cannot be jointly optimized in this benchmark. Within the two paths studied, neither dominates the other: A has fewer missed tasks and B has lower accumulated risk. The statement concerns the two paths, not the set of all possible schedules, and it does not exclude the existence of a third schedule that is better on both. The benchmark does not search for one.

The practical reading is limited but useful. A planner who is told that rescheduling is neutral under comfortable capacity can avoid the cost of changing committed start dates in that regime. A planner who is told that rescheduling redistributes harm under scarce capacity learns that the decision to reschedule is a decision about whose deadline to protect, which should be made explicitly. The paper does not recommend either path.


# Limitations

The results are subject to the following limitations, each of which restricts how far they can be generalized.

**Size and structure of the benchmark.** The instance has twenty tasks and one fixed precedence graph. The graph has a single long chain, a few short chains and four unconnected tasks, and other topologies, for example wide graphs with many parallel branches or deep graphs with long dependency chains, were not tested. Results at this size say nothing about portfolios of hundreds or thousands of assets.

**One event per experiment.** Each experiment applied a single event, either one operational delay or one operational delay combined with one forecast revision. Sequences of events, in which a rescheduler acts repeatedly and each decision conditions the next, were not studied. The behavior of a rescheduler that is invoked many times is not implied by its behavior when it is invoked once.

**No isolation of EDF.** The independent contribution of EDF to the tradeoff in D-010 remains unisolated. The experiments did not vary the priority rule. Any statement about why path B displaced F2 is a statement about the schedule, not an attribution to a component.

**Rescheduler design.** The rescheduler of version 0.1 has no threshold-based trigger and does not interrupt running tasks. It acts at every event, and it can only move tasks that have not started. A rescheduler with a trigger rule, or one permitted to interrupt a running task at a cost, may behave differently, and no claim is made about it.

**Resource requirements.** Resource demands were restricted to one or two units, and capacities to two and three. The behavior at other demands and capacities, including the question of where between two and three the transition occurs, is not known from these experiments. With only two capacity values, no trend or threshold can be inferred.

**Tested ranges of the parameters.** The data lifetimes $Y$, the durations $X$ and the forecast $Z$ were restricted to the tested ranges: lifetimes of 8 to 60 months (and twice that in three experiments), durations of 2 to 8 months, and $Z$ of 96 and 86. No claim is made outside these ranges.

**Stability metrics in the one non-neutral case.** The three stability metrics take their extreme values in the four neutral experiments. In D-010, the only experiment in which the schedules differ, the values of the metrics are not part of the reported set. The stability dimension of the comparison is therefore documented fully only where it is trivial.

**Deterministic single runs.** Each experiment is one deterministic run. Exact values are reported, but there is no distribution over instances and therefore no estimate of how often neutrality or the tradeoff would occur over a population of instances.

**Synthetic data and abstraction.** All tasks are synthetic. The model abstracts away organizational effects such as approval delays, vendor dependencies, staged rollouts and the cost of changing a committed date, which determine the real cost of moving a start time. The stability metrics count movement but do not price it.

**Measurement history.** Three measurement errors were found and corrected during the campaign. The final values are those of the corrected implementation, and the automated test suite is run against them, but the history shows that this class of error occurs, and that the reported values are as reliable as the tests and diagnostics that protect them.

Larger graphs, multiple events, and alternative priority orders are explicitly deferred.

# Conclusion

This paper described Q-Migrate version 0.1, a state model and a pair of responses for scheduling the migration of long-lived data to quantum-safe protection when the forecast of quantum arrival or the execution of the plan changes. The state model keeps the forecast as an absolute date and so separates the effect of new information from the effect of time passage. Two risk indicators, early-warning pressure and missed-deadline violation, are kept separate. The static baseline combines topological order with earliest-deadline-first priority under exclusive resources. The rescheduler freezes running tasks as reservations and re-solves the pending and ready tasks from their remaining durations. Three stability metrics describe how far a response moves the schedule.

Five experiments were run on a twenty-task reference graph with a single event. At capacity three, dynamic rescheduling was neutral across four event configurations: a critical-path delay, a non-critical delay, a combined delay and forecast revision, and a tight-deadline portfolio. At capacity two, it became active and produced a tradeoff: lower cumulative pressure (4752 to 4582) and lower cumulative violation (3345 to 3023), with one additional missed task (6 to 7) and an unchanged makespan of 61. The additional missed task was F2, whose final margin moved from +8 to $-17$ because no window with two free units existed before month 45. The tradeoff is operationally explained by resource scarcity. The independent contribution of EDF to it remains unisolated, and the paper makes no claim that rescheduling improves performance in general.

**Open questions.** Several questions are deferred. Whether a trigger rule or an interruption threshold changes the capacity-two result is not known. Whether the tradeoff survives on larger graphs, under sequences of events, or under other priority orders is not known. Whether the priority rule or the reservation mechanism is responsible for the displacement of F2 is the most direct unanswered question, and it can be addressed by an experiment that varies the rule while holding the rescheduler fixed. Whether the transition between neutrality and activity lies between capacities of three and two, or elsewhere, requires a finer sweep of capacity.

**Contribution.** The contribution of the paper is a reproducible benchmark and an honest empirical record. The record includes the neutral cases, which are the majority; the tradeoff case, in which the result depends on which objective is preferred; and the measurement corrections made along the way. A benchmark that reports only the cases in which a method helps would be shorter, and less informative.

# Reproducibility and Data Availability

**Version and archive.** The results in this paper correspond to Q-Migrate version 0.1.0. The project is archived under the digital object identifier 10.5281/zenodo.24949611, resolvable at <https://doi.org/10.5281/zenodo.24949611>. The code is released under the MIT licence, and the documentation and this paper under the Creative Commons Attribution 4.0 licence (CC BY 4.0).

**Code.** The implementation is in `src/qmigrate/`. It contains the state model, the static baseline, `schedule_with_reservations`, the rescheduler, the no-reschedule reference path and the stability metrics.

**Tests.** The automated test suite is in `tests/` and comprises 40 tests, all of which pass.

**Experiment scripts.** The experiments are run by `scripts/run_event_*.py`, and the resource-scarcity experiment by `scripts/run_d010_resource_scarcity.py`.

**Diagnostics.** The diagnostic scripts `scripts/trace_i2.py` and `scripts/trace_resources_d010.py` produce diagnostic traces, one for task I2 and one for the resource occupancy in D-010 (Figure 5).

**Decision log.** The decisions made during the campaign, including the design choices and the corrections of Section 7.3, are recorded in `docs/decisions/log.md`, entries D-001 to D-011.

**Data.** All task data are synthetic and are reproduced in Appendices B and C. No external data set is used. The experiments are deterministic, so that a rerun of the scripts at the archived version reproduces the values in Section 6 exactly.

**Figures.** The figures of this paper were redrawn for legibility, with light backgrounds and annotated values.

**Citation.** The project is cited with the following BibTeX entry.

```
@software{baladi_quantplan_2026,
  author    = {Baladi, Samir},
  title     = {{Q-Migrate}: Dynamic Rescheduling for Quantum-Safe
               Data Migration under Joint Temporal and
               Operational Uncertainty},
  year      = {2026},
  version   = {0.1.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.24949611}
}
```

# Acknowledgments {-}

The author thanks the Ronin Institute / Rite of Renaissance for institutional support. No external funding was received for this work.

# Author Contributions {-}

Samir Baladi: Conceptualization, Methodology, Software, Validation, Formal Analysis, Investigation, Data Curation, Writing — Original Draft, Writing — Review & Editing, Visualization, Project Administration.

# Conflict of Interest {-}

The author declares no competing interests.

# Funding {-}

This research received no specific grant from any funding agency in the public, commercial, or not-for-profit sectors.


# References {-}

```{=latex}
\begingroup\small
\refitem{Abumaizar, R. J., \& Svestka, J. A. (1997). Rescheduling job shops under random disruptions. \textit{International Journal of Production Research, 35}(7), 2065--2082.}
\refitem{Baladi, S. (2026a). \textit{QuantGuard: Securing networks via post-quantum hybrid cryptography and crypto-agile architectures} (Version 0.2.0). Zenodo. doi:10.5281/zenodo.24766430}
\refitem{Baladi, S. (2026b). \textit{ChronoCert: Decoupling certificate lifetime and data shelf-life for quantum risk assessment and PQC migration planning in TLS chains} (Version 0.1.0). Zenodo. doi:10.5281/zenodo.24852108}
\refitem{Baladi, S. (2026c). \textit{QuantPlan: Migration decision stability under joint temporal and operational uncertainty} (Version 0.1.0). Zenodo. doi:10.5281/zenodo.24856394}
\refitem{Baladi, S. (2026d). \textit{Q-Migrate: Dynamic rescheduling for quantum-safe data migration under joint temporal and operational uncertainty} (Version 0.1.0; BibTeX key baladi\_quantplan\_2026). Zenodo. doi:10.5281/zenodo.24949611}
\refitem{Bidot, J., Vidal, T., Laborie, P., \& Beck, J. C. (2009). A theoretic and practical framework for scheduling in a stochastic environment. \textit{Journal of Scheduling, 12}(3), 315--344. doi:10.1007/s10951-008-0080-x}
\refitem{B\l a\.zewicz, J., Lenstra, J. K., \& Rinnooy Kan, A. H. G. (1983). Scheduling subject to resource constraints: Classification and complexity. \textit{Discrete Applied Mathematics, 5}(1), 11--24. doi:10.1016/0166-218X(83)90012-4}
\refitem{Brucker, P., Drexl, A., M\"ohring, R., Neumann, K., \& Pesch, E. (1999). Resource-constrained project scheduling: Notation, classification, models, and methods. \textit{European Journal of Operational Research, 112}(1), 3--41. doi:10.1016/S0377-2217(98)00204-5}
\refitem{Dertouzos, M. L. (1974). Control robotics: The procedural control of physical processes. In \textit{Information Processing 74: Proceedings of IFIP Congress 74} (pp.\ 807--813). North-Holland.}
\refitem{ETSI. (2024). \textit{Cyber; Quantum-safe cryptography (QSC); A repeatable framework for quantum-safe migrations} (ETSI TR 104 016). European Telecommunications Standards Institute.}
\refitem{Fall, A. A. (2026). \textit{Beyond Mosca's heuristic: Supported is not protected in post-quantum migration} (Report 2026/2318). IACR Cryptology ePrint Archive.}
\refitem{Figueira, L. de O., Duarte, L. O., \& Silva, R. L. (2026). Prioritizing post-quantum migration in synthetic cryptographic inventories with machine learning and QUBO optimization. In \textit{Workshop Cibersegurança Quântica: Teoria, Tecnologias e Aplicações, Simpósio Brasileiro de Cibersegurança (SBSeg 2026)} (pp.\ 843--849). doi:10.5753/sbseg\_estendido.2026.30625}
\refitem{Garey, M. R., \& Johnson, D. S. (1979). \textit{Computers and intractability: A guide to the theory of NP-completeness}. W. H. Freeman.}
\refitem{Gidney, C. (2025). \textit{How to factor 2048 bit RSA integers with less than a million noisy qubits} (arXiv:2505.15917).}
\refitem{Gidney, C., \& Eker\aa, M. (2021). How to factor 2048 bit RSA integers in 8 hours using 20 million noisy qubits. \textit{Quantum, 5}, 433. doi:10.22331/q-2021-04-15-433}
\refitem{Graham, R. L. (1969). Bounds on multiprocessing timing anomalies. \textit{SIAM Journal on Applied Mathematics, 17}(2), 416--429. doi:10.1137/0117039}
\refitem{Gupta, A. (2026). Explainable temporal relational learning for constraint-aware PQC migration in a constructed energy-sector benchmark. \textit{Discover Artificial Intelligence, 6}, Article 1880. doi:10.1007/s44163-026-02760-5}
\refitem{Hartmann, S., \& Briskorn, D. (2010). A survey of variants and extensions of the resource-constrained project scheduling problem. \textit{European Journal of Operational Research, 207}(1), 1--14. doi:10.1016/j.ejor.2009.11.005}
\refitem{Herroelen, W., \& Leus, R. (2005). Project scheduling under uncertainty: Survey and research potentials. \textit{European Journal of Operational Research, 165}(2), 289--306. doi:10.1016/j.ejor.2004.04.002}
\refitem{Kendall, M. G. (1938). A new measure of rank correlation. \textit{Biometrika, 30}(1--2), 81--93. doi:10.2307/2332226}
\refitem{Kolisch, R. (1996). Serial and parallel resource-constrained project scheduling methods revisited: Theory and computation. \textit{European Journal of Operational Research, 90}(2), 320--333. doi:10.1016/0377-2217(95)00357-6}
\refitem{Kolisch, R., \& Hartmann, S. (1999). Heuristic algorithms for the resource-constrained project scheduling problem: Classification and computational analysis. In J. We\k{g}larz (Ed.), \textit{Project scheduling: Recent models, algorithms and applications} (pp.\ 147--178). Springer. doi:10.1007/978-1-4615-5533-9\_7}
\refitem{Leon, V. J., Wu, S. D., \& Storer, R. H. (1994). Robustness measures and robust scheduling for job shops. \textit{IIE Transactions, 26}(5), 32--43. doi:10.1080/07408179408966626}
\refitem{Liu, C. L., \& Layland, J. W. (1973). Scheduling algorithms for multiprogramming in a hard-real-time environment. \textit{Journal of the ACM, 20}(1), 46--61. doi:10.1145/321738.321743}
\refitem{Loebenberger, D., Hirsch, E., Gazdag, S.-L., Herzinger, D., N\"ather, C., \& Stegh\"ofer, J.-P. (2025). \textit{On the formalization of cryptographic migration} (arXiv:2408.05997v4).}
\refitem{Moody, D., Perlner, R., Regenscheid, A., Robinson, A., \& Cooper, D. (2024). \textit{Transition to post-quantum cryptography standards} (NIST IR 8547, initial public draft). National Institute of Standards and Technology. doi:10.6028/NIST.IR.8547.ipd}
\refitem{Mosca, M. (2018). Cybersecurity in an era with quantum computers: Will we be ready? \textit{IEEE Security \& Privacy, 16}(5), 38--41. doi:10.1109/MSP.2018.3761723}
\refitem{Mosca, M., \& Piani, M. (2024). \textit{2024 quantum threat timeline report}. Global Risk Institute.}
\refitem{NIS Cooperation Group. (2025). \textit{A coordinated implementation roadmap for the transition to post-quantum cryptography}. European Commission.}
\refitem{NIST. (2024a). \textit{Module-lattice-based key-encapsulation mechanism standard} (FIPS 203). U.S. Department of Commerce. doi:10.6028/NIST.FIPS.203}
\refitem{NIST. (2024b). \textit{Module-lattice-based digital signature standard} (FIPS 204). U.S. Department of Commerce. doi:10.6028/NIST.FIPS.204}
\refitem{NIST. (2024c). \textit{Stateless hash-based digital signature standard} (FIPS 205). U.S. Department of Commerce. doi:10.6028/NIST.FIPS.205}
\refitem{Ouelhadj, D., \& Petrovic, S. (2009). A survey of dynamic scheduling in manufacturing systems. \textit{Journal of Scheduling, 12}(4), 417--431. doi:10.1007/s10951-008-0090-8}
\refitem{Sha, L., Abdelzaher, T., {\AA}rz\'en, K.-E., Cervin, A., Baker, T., Burns, A., Buttazzo, G., Caccamo, M., Lehoczky, J., \& Mok, A. K. (2004). Real time scheduling theory: A historical perspective. \textit{Real-Time Systems, 28}(2--3), 101--155. doi:10.1023/B:TIME.0000045315.61234.1e}
\refitem{Shaw, A. (2026). \textit{Cost of delay for post-quantum migration: Putting classical and harvest-now-decrypt-later risk on one ordered list} (arXiv:2610.09029).}
\refitem{Shor, P. W. (1997). Polynomial-time algorithms for prime factorization and discrete logarithms on a quantum computer. \textit{SIAM Journal on Computing, 26}(5), 1484--1509. doi:10.1137/S0097539795293172}
\refitem{Soto Mac\'ia, I. (2026). \textit{Towards a Quantum Risk Index: A risk-based framework for prioritizing post-quantum cryptography migration} [SSRN abstract 7089238]. SSRN.}
\refitem{Ullman, J. D. (1975). NP-complete scheduling problems. \textit{Journal of Computer and System Sciences, 10}(3), 384--393. doi:10.1016/S0022-0000(75)80008-0}
\refitem{Vieira, G. E., Herrmann, J. W., \& Lin, E. (2003). Rescheduling manufacturing systems: A framework of strategies, policies, and methods. \textit{Journal of Scheduling, 6}(1), 39--62. doi:10.1023/A:1022235519958}
\refitem{Wu, S. D., Storer, R. H., \& Chang, P.-C. (1993). One-machine rescheduling heuristics with efficiency and stability as criteria. \textit{Computers \& Operations Research, 20}(1), 1--14.}
\endgroup
```

\newpage

# Appendix A — Nomenclature {-}

Table: Nomenclature.

| Symbol / term | Definition |
|--------------|----------------------------------------------|
| CRQC | Cryptographically relevant quantum computer: a quantum computer able to break the deployed public-key algorithms in a practically relevant time. |
| EDF | Earliest deadline first: a priority rule that favors the ready task with the nearest deadline. |
| $Z_{\mathrm{forecast}}$ ($Z$, $Z_t$) | Forecast of the CRQC arrival, expressed as an absolute date on the planning calendar. |
| $Z_{\mathrm{rem}}(t)$ | Remaining time to the forecast arrival, $Z_t - t$. |
| $Y_{\mathrm{data},i}$ ($Y_i$) | Confidentiality lifetime of the data protected by task $i$, in months. |
| $X_i$ | Migration duration of task $i$, in months. Note that $X$ and $Y$ are assigned the other way round relative to Mosca (2018). |
| $D_i$ | Deadline of task $i$, $D_i = Z - Y_i$. |
| $M_i(t)$ | Margin of task $i$ at time $t$, $Z_{\mathrm{rem}}(t) - Y_i - X_i(t)$. |
| $M_{i,\mathrm{final}}$ | Final margin, $Z - t^{\mathrm{finish}}_i - Y_i$. |
| $P_i(t)$ | Early-warning pressure, $\max(0, M_{\mathrm{safe}} - M_i(t))$. |
| $V_i(t)$ | Violation, $\max(0, -M_i(t))$. |
| $X_{\mathrm{remaining}}$ | Remaining duration of a task at the event time. |
| $M_{\mathrm{safe}}$ | Safety margin below which early-warning pressure is positive; a configuration constant. |
| $S_{\mathrm{order}}$ | Order stability: one minus the fraction of comparable pairs whose start order changed. |
| $S_{\mathrm{absolute}}$ | Absolute stability: one minus the fraction of comparable tasks whose start time changed beyond a tolerance. |
| $D_{\mathrm{start}}$ | Mean absolute change of start time over comparable tasks, in months. |
| A | Comparator without rescheduling (corrected reference path). |
| B | Comparator with rescheduling using reservations. |
| RUNNING | Status of a task that has started and not yet ended. |
| PENDING | Status of a task whose predecessors are not all completed. |
| READY | Status of a task whose predecessors are completed and which has not started. |
| COMPLETED | Status of a task that has ended. |
| $C$ | Capacity: the number of resource units in the shared pool. |
| $u_i$ | Resource units required by task $i$ ($u_i \in \{1, 2\}$). |

\clearpage

# Appendix B — Reference Scenario {-}

Table: Reference scenario: 20 tasks with original data lifetimes $Y$ and durations $X$ (months), resource units, and predecessors.

| ID | Y (orig) | X | res | predecessors |
|----|----------|---|-----|--------------|
| A1 | 8  | 4 | 1 | — |
| A2 | 10 | 6 | 1 | — |
| B1 | 12 | 3 | 1 | A1 |
| B2 | 14 | 5 | 2 | A1 |
| C1 | 16 | 2 | 1 | — |
| C2 | 18 | 4 | 1 | B1 |
| D1 | 20 | 7 | 2 | A2 |
| D2 | 22 | 3 | 1 | — |
| E1 | 25 | 5 | 1 | C1 |
| E2 | 28 | 6 | 1 | — |
| F1 | 30 | 2 | 1 | D2 |
| F2 | 32 | 4 | 2 | — |
| G1 | 35 | 8 | 1 | E1, F1 |
| G2 | 38 | 3 | 1 | — |
| H1 | 40 | 5 | 1 | G2 |
| H2 | 45 | 4 | 2 | G1 |
| I1 | 50 | 2 | 1 | — |
| I2 | 52 | 6 | 1 | H1 |
| J1 | 55 | 3 | 1 | — |
| J2 | 60 | 8 | 1 | H2, I2 |

# Appendix C — Reference DAG Edge List {-}

```
A1 -> B1
A1 -> B2
B1 -> C2
A2 -> D1
C1 -> E1
D2 -> F1
E1 -> G1
F1 -> G1
G1 -> H2
G2 -> H1
H1 -> I2
H2 -> J2
I2 -> J2
```



## Conversion to PDF

The reference PDF was produced from this Markdown source with a LaTeX template (page background, running header, hyperlinked DOI). A plain conversion uses Pandoc:

```
pandoc paper.md -o paper.pdf --pdf-engine=xelatex \
  --listings --number-sections --resource-path=.
```

**Overleaf alternative.** Create a project, upload `paper.md` and the `figures/` folder, convert the Markdown to LaTeX locally with `pandoc paper.md -s -o paper.tex --number-sections`, upload the resulting `paper.tex`, and compile with XeLaTeX or pdfLaTeX.

**Figure resolution.** The figures supplied with this version were redrawn at 300 dpi. The original 1408×768 PNG files are suitable for screen reading; for 300 dpi print at full page width they should be regenerated or upscaled.
