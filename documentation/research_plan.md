# PRIVEX research plan

## Research question

Can relationships among detected attributes and their rarity in a defined reference population identify re-identification risk that plain PII detection misses, and can targeted transformations reduce that risk while preserving useful information?

## Evaluation corpus

Build a low-cost corpus of synthetic resumes, HR letters, medical forms, and emails. Add public PII-labelled datasets only when their licenses, permitted uses, and annotation formats have been checked. Keep document text and labels separate from the reference population used to calculate uniqueness.

The current detector and the bundled 4,000-row classifier dataset are prototypes, not a validated corpus. Synthetic population rows must not be presented as real-world evidence.

## Four-way comparison

1. **Direct detection:** regex and NER entity detection.
2. **Context-aware:** direct detection plus document context and quasi-identifier combinations.
3. **Relationship-based:** context analysis plus entity relationship features.
4. **Full framework:** relationship analysis, population-relative uniqueness, and least-destructive transformation recommendations.

Run each stage on the same held-out documents and report cases where the baseline misses a contextual exposure.

## Uniqueness and transformations

For each document subject, compare unambiguous quasi-identifiers against an explicitly supplied reference population. Report the number of matching records (`k`) and the prototype indicator `100 / k`. This is a relative uniqueness indicator, not a calibrated probability. State the population size, fields used, and matching assumptions. Current estimates combine supported values across one submitted document; use one subject per document.

Given a target minimum group size, select the set of quasi-identifiers that reaches the target with the lowest prototype field-weight cost. The weights are assumptions, not measured utility. Report before/after `k`, transformation cost, and separately measured utility loss. Evaluate whether the transformed document actually removes the selected attributes.

## Metrics

- Entity precision, recall, and F1 by category.
- Contextual exposure detection precision, recall, and F1.
- Uniqueness and target-k attainment on held-out populations.
- Number and cost of recommended transformations.
- Utility retained after transformation.
- Latency and failure rate.

Do not treat classifier accuracy on labels produced by the same scoring rule as evidence of predictive quality. The existing risk classifier is paused as a product capability until independent labels and held-out evaluation exist.

## Current implementation boundary

Population-relative uniqueness and minimal quasi-identifier transformation selection are now prototyped for the supported classroom, seat, and department fields. The reference population is supplied by the analyst and is not retained. Relationships use paragraph-local co-occurrence, not a validated semantic relation extractor. Real NER, a licensed document corpus, broader quasi-identifier coverage, and a formal utility metric remain research tasks.

Classroom record retrieval and its authorization tests are legacy security demonstrations, not the research contribution. Keep them out of the main product narrative unless the scope changes.
