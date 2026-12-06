# Track 1 · Coding Task Factory

Mentalist generates five independent feature-development packages for pallets/click 8.3.1, commit `1d038f270701498433cb432f54db89f95f07a845`. Click is the single selected starter repository. Its BSD-3-Clause license accompanies the source snapshot. The research dashboard continues to host the original Track 2 project.

## Run the factory

In the web app, open **Coding Task Factory** and choose **Generate all five tasks**, or expand a specific feature. The API builds a new ZIP on demand from the bundled clean Git archive. The hosted function generates artifacts; Docker and Harbor run on the evaluator's machine.

To regenerate from a local checkout, run the following from the Mentalist repository root with Python 3.11+, Git, and an empty output destination:

```sh
git clone --branch 8.3.1 --depth 1 https://github.com/pallets/click.git click-source
python -m backend.app.task_factory.generate click-source generated-tasks
pip install 'harbor==0.25.0'
harbor run -p generated-tasks -a nop -k 1 -n 2 -o harbor-jobs --job-name baseline
harbor run -p generated-tasks -a oracle -k 1 -n 2 -o harbor-jobs --job-name oracle
```

Use Linux or WSL with Docker Engine and Docker Compose v2. The container build downloads dependencies. Test execution requires no credentials or external service. Harbor handles container lifecycle. To retain environments for inspection, append `--no-delete`.

## Variation and artifact design

The clean-clone path checks HEAD and rejects uncommitted changes. The factory reads Click's source modules and test AST, checks that each proposed API is absent from the pinned base, constructs a unified patch against that source, and emits isolated packages. Each recipe defines a public contract, implementation and independent pytest assertions. This is a deterministic, bounded catalog of five feature families. Regenerating the catalog preserves the same tasks. Codex assisted in writing recipes and tooling; generation and grading use no inference calls.

| Task | New behavior under evaluation |
|---|---|
| Duration option | Parse ordered compound time units into integer seconds; reject malformed values |
| Prefix group | Resolve unambiguous command prefixes, honor exact matches and hidden commands |
| Context value | Inject a value from the closest matching mapping in a nested context chain |
| JSON Lines output | Stream compact Unicode records, route stderr, stop on invalid input and preserve prior writes |
| Runner matrix | Run named CLI cases in isolated directories, preserve ordering and continue after command failure |

The environment directory holds a Dockerfile and a pristine Git archive. Instructions, solution patch and verifier are separate Harbor components. The grader runs the full upstream suite, a superset of the regression witness IDs listed in pass_to_pass.json. It then runs each fail_to_pass node and derives partial credit from pytest's JUnit records. Any regression failure sets the reward to zero.

## Reproducibility and review

The clean image test recorded 1,314 passed, 21 skipped and one expected failure. During development a Windows Git archive included CRLF source text and the Linux oracle could not apply its patch. The generator now explicitly requests canonical LF content during git archive. The final evidence bundle includes the per-trial feature and regression output, scalar rewards and Harbor job summaries. Inspect the test sources and oracle patches as well as the scores. This factory evaluates new Click APIs on a pinned release and makes no claim about every future release.

Measured rewards for all five generated packages were **0.0 baseline and 1.0 oracle**, with all upstream regression runs passing. A deliberate duration-conversion mutation (360 seconds per hour) earned **0.75**, as one of four feature checks failed. [Sample packages](track1/click-harbor-packages.zip) · [Verifier logs and results](../frontend/public/assets/harbor-validation.zip).

[Watch the one-minute factory walkthrough](track1/Mentalist-Harbor-walkthrough.mp4) · [English captions](track1/Mentalist-Harbor-walkthrough.en.srt).
