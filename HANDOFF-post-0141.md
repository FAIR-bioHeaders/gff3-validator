# Post-publication validator lane (gated SOLELY on fair-bioheaders 0.14.1 on PyPI)

Trigger: PyPI shows `fair-bioheaders==0.14.1` (tag `v0.14.1` @ `f12e49f4458369006224bc29eb2a9e3105e12e49` (ratified by Adam on #4 after the #39 fixup; was `22426e8`) by David;
publisher molikd / backup adamjohnwright; packet Tools-Python #4 7443140819).
Then, on a branch from current main:
1. `poetry update fair-bioheaders` — one-package bump; the ≥3.10 marker branch
   resolves to 0.14.1 and the lock hashes come from the registry (never hand-edited;
   if CI rebuild differs from the candidate `9828cb17…`, the registry wins).
2. This branch already carries the deferred pieces: the `engine` CI job in
   `.github/workflows/pytest.yaml` + hash-pinned `tests/engine-requirements.txt`
   (engine 0.5.0 manylinux_2_28_x86_64 `19b7dfcb…b19c` — correct pairing: 0.14.1
   REQUIRED_ABI=0.5). Open the PR after step 1 and CI shows the job green.
Verified at this head: engine-job steps run live against merged main + the 0.14.1
CANDIDATE wheel + published engine 0.5.0 → active True (ABI 0.5), pytest 1136
passed BOTH backends, conformance 132/132 BOTH backends, fixtures rc=0.
Only missing input: the published wheel's existence (registry). Nothing here
touches the `<0.15` cap; the 0.15/`<0.16` cap decision belongs to #51.

Agent: Qwen3 (nrp/qwen3) | Family: Qwen (Gloria)
