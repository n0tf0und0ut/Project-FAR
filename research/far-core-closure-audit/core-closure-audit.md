# FAR exact-core closure audit: a counterexample, boundaries, and disposition

Status: **Research candidate; not a canonical amendment or external replication.**
Audited protected-main baseline: 5c54e7d0c042c4b8abc5b6e406def4c23eaf0675.
The v1.0 and v1.1 accepted artifacts, claim ledger, exports and frozen evidence remain untouched.

## Verdict

The deterministic set-theoretic core survives this audit: exact sufficiency is kernel inclusion; the behavioral quotient is coarsest; action descent holds under the stated continuation-closure hypothesis. One summary overstates that last hypothesis. Correct that sentence through the governed correction process; do not reopen the theorem it summarizes. The mathematical core can remain closed at its exact scope. Full correspondence between the prose and the current Lean counterparts, external validity of selected contracts, and external replication are separate open questions.

### Demonstrated wording defect

The v1.1 terminal-kernel summary, item 3, says dynamic/compositional adequacy *requires* the declared test/context family to contain the relevant continuations. If read as literal containment, it is false. Let X = {0,1}, the sole test t(x) = x, and action a(x) = 1−x. The continuation test t∘a is absent from the family. The observation map is injective, so its quotient identifies no unequal states and the action descends. Theorem 3 in the incorporated v1.0 states literal closure as a sufficient hypothesis and remains correct.

Proposed replacement (not applied to the accepted artifact):

> Dynamic descent holds exactly when each admitted action preserves observational equivalence. Equivalently, the existing quotient determines every admitted continuation's behavior. Closure of the declared test family under precomposition is sufficient, not necessary.

The proposed sentence concerns total deterministic actions and their finite compositions, not stochastic actions or infinite interaction.

## Proofs and limits

### 1. Exact static and changing contracts

Given total maps r:X→R and b:X→B, a decoder on r(X) exists iff ker(r)⊆ker(b). Necessity follows by applying the decoder to equal representations. For sufficiency define d(r(x))=b(x); kernel inclusion makes this definition independent of the representative, and the image condition makes it unique. No uniqueness is claimed on unreachable values of R. Any exact representation maps onto X/ker(b) by assigning its represented states their observation class.

For any set-indexed family (b_i), let K = ⋂_i ker(b_i). The same argument shows X/K is the coarsest representation simultaneously sufficient for all members. If one representation is individually coarsest for each i, its kernel must equal each ker(b_i); conversely if those kernels agree, their quotient does the job. The empty-family joint quotient is given by the total relation. The nontrivial-domain impossibility is about the **unrestricted** family with both constant and separating behavior, not every restricted family or the existence of a universally sufficient identity representation.

### 2. Exact continuation closure and finite proof receipts

Let A be a set of total actions a:X→X, and let b be the immediate behavior map. Define K* by x K* y iff b(w(x))=b(w(y)) for every finite action word w, including the empty word. K* is an equivalence (intersection of equivalences), lies inside ker(b) (empty word) and is action-stable (prepend the action to any continuation). If L⊆ker(b) is action-stable, induction along words shows x L y implies x K* y. Thus K* is the greatest stable equivalence refining immediate observations.

For finite X, start with the partition P₀ by b. Refine by current class and the list of all action-successor classes. By induction P_d distinguishes precisely words of length at most d; equality of successive partitions gives a fixed point. With n states and k initial classes there are at most n−k strict refinements. On a unary chain 0→1→…→n−1→n−1 with the last state alone marked, states 0 and 1 first differ at depth n−2. This shows sharpness when k=2. For finite, explicitly supplied actions, a negative certificate is a pair plus a distinguishing word; an adequate proposed quotient admits a direct check of output homogeneity and action stability. A coarseness claim also needs the refinement result or equivalent evidence. This is standard finite-state partition refinement, not a novelty claim; see [Hopcroft's original algorithm](https://www.cs.cmu.edu/~cdm/resources/Hopcroft1971.pdf) and existing FAR draft [#663](https://github.com/n0tf0und0ut/Project-FAR/pull/663).

### 3. Stochastic descent is a different requirement

On a finite set with an action-indexed Markov kernel P_a, the quotient kernel on classes exists exactly when, for all equivalent x,y, every action a and every class C, ∑_{z∈C}P_a(x,z)=∑_{z∈C}P_a(y,z). Necessity follows by pushforward to quotient classes; sufficiency defines a representative-independent transition whose probabilities sum to one. For output-preserving quotients start with the observation partition and split by the old class and transition masses into its classes. Each split preserves any output-preserving lumpable finer partition because a current class is a disjoint union of that finer partition's classes. Iteration terminates on finite X, and the fixed point is therefore the coarsest such partition. Equal immediate observations alone do not imply lumpability. This result does not claim equivalence to every trace or prediction criterion for stochastic processes.

### 4. Approximate sufficiency does not have the same universal quotient

Take target values 0,2,4 and per-case absolute error at most 1. A block {0,2} can predict 1; a block {2,4} can predict 3. The two partitions are sufficient and any common coarsening merges all three. This cannot be sufficient because the tolerance intervals for 0 and 4 are disjoint. Randomization does not repair this under worst-per-case expected absolute loss: any common prediction Y satisfies E|Y|+E|Y−4|≥4, incompatible with each error being at most 1. Thus a greatest adequate partition need not exist. Do not strengthen the W5 Pareto results into an approximate analogue of the exact quotient theorem.

### 5. Other false transfers to rule out

- Set-level decoding does not imply measurable or continuous decoding. Give {0,1} a discrete topology for X and B and an indiscrete one for R. Take both underlying maps to be identity. Kernel inclusion is true and the underlying set decoder exists, but it is not continuous. The analogous sigma-algebra construction is not measurable.
- The frame-subtracted residue is generally not deductively closed. If the fixed class of models all satisfy P and Q, and Γ={P}, then Q is in the residue but P∨Q is not, even though Q entails P∨Q. With an empty class of models, every sentence is vacuously common; this is not evidence. An inconsistent Γ has full classical deductive closure, so its residue is empty. Neither alters v1.1's corrected dependence.
- A quotient proved against model tables cannot establish that the tables cover the real system. In particular, finite observed traces alone cannot establish a complete, unstated continuation family. The contract and environment assumptions must be justified separately.

## Converge existing work; do not relabel it

- [#665](https://github.com/n0tf0und0ut/Project-FAR/pull/665) reconstructs the exact kernel and adds contract-identifiability results. Keep it scoped as Research; a separate derivation is not external replication.
- [#663](https://github.com/n0tf0und0ut/Project-FAR/pull/663) already owns effective-quotient refinements and the distinction between finite model computation and real-source correspondence. Cross-reference it rather than creating a competing core theorem family.
- [#679](https://github.com/n0tf0und0ut/Project-FAR/pull/679) is source-level statement-lock assurance with an additive finite-panel lemma; it is not an elaborated proposition or prose-equivalence certificate.
- [#680](https://github.com/n0tf0und0ut/Project-FAR/pull/680) proposes a correspondence protocol. A source-extracted unsealed packet is not independently prepared or approved for distribution. Do not bypass EFR or claim I3.
- v1.1 §6 records W1 as open when that artifact was written. Use the canonical current project status for administrative status; it records the subsequent limited W1 result. This historical lag is not a mathematical contradiction.

To close the assurance gap (LIM-052), check the actual proposition for each claim, not its label. Prioritize W2 interfaces for transport/non-selection (006), syntax-derived counts (007/008), observed finite panels (009), actual logical semantics vs abstract operators (010), and arbitrary separating families vs a single test (012). Record definitional changes as such (013); preserve the bounded MLL scope (014). Require exact-head Lean compilation, dependency and axiom receipts, and review of the map between formal premises and intended language. Do not upgrade the accepted ledger in this candidate.

## Reproducible evidence

Run `python research/far-core-closure-audit/far_boundary_checks.py` from the repository root. It independently enumerates candidate partitions for 256 contract-family pairs, 3,985 finite deterministic models (one action, including the empty model), 1,099 finite stochastic models (one action, denominator two, up to three nonempty states), and checks 11 sharp-depth controls and the explicit continuation/approximation counterexamples. These are executed finite controls, not a Lean run, empirical superiority evidence, or a proof beyond their instances. The general arguments above are separate analytic proofs. No external reviewer or canonical promotion is asserted.
