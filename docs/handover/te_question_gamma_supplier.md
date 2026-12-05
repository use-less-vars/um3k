# Question for the TE: what supplies the propagation constant for C12?

## The question

Given that the two-plane phase-progression route is excluded by the contract's own
lineage clause and the 2D eigenvalue route yields a lossless beta with no alpha,
which concession does the TE authorise for C12: (i) restrict C12 to the lossless
case, with alpha declared identically zero and beta(f) supplied as a labelled
MODEL/SYNTHETIC contribution from the 2D eigenvalue route, or (ii) name the
admissible alpha route, if one exists in the tree?

## Why it is blocking

- Both candidate routes exist in the tree, and both fail the five-item supplier
  contract (docs/handover/te_review_v9_request.md:207-211). Neither can be wrapped
  into compliance without adding physics.

- Route 1, `emfit/independent_alpha.py`, takes alpha and beta from one two-plane
  record (`emfit/independent_alpha.py:190-227`, `emfit/independent_alpha.py:230-274`).
  That is the same data C12 inverts: "A gamma derived from these same two planes is
  B's ratio ... it is the same data C12 inverts"
  (docs/handover/te_review_v9_request.md:310). It is therefore disqualified by the
  lineage item rather than merely incomplete, and the refusal that fires is
  `GAMMA_LINEAGE_OVERLAPS_RECORD` (docs/handover/te_review_v9_request.md:484).

- Route 2, `emfit/mode2d.py`, gives beta and cannot give alpha: the pencil is real
  and symmetric by construction (`emfit/mode2d.py:30-35`) and every material input
  is cast to float (`emfit/mode2d.py:417-420`). There is no loss parameter in the
  formulation to differentiate.

- Item 3, the declared 2x2 covariance of the product `G = g*d`, is unreachable from
  either route: neither routine forms the product, so a wrapper would have to invent
  the covariance model rather than transcribe one
  (docs/handover/te_review_v9_request.md:259, docs/handover/te_review_v9_request.md:426).
  Neither carries `d` as a quantity with an uncertainty: one holds it as a bare
  constant, the other has no separation at all.

## What an answer would settle

Whichever branch is chosen fixes the supplier's label and its uncertainty model, and
no C12 gate can pass on either branch until it is settled, nor can a synthetic gamma
turn a conditional calculation into a measured physical result
(docs/design/te_rulings_v10.md:220, docs/design/te_rulings_v10.md:266).
