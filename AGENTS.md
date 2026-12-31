# InjectLab

Spec: `PLAN.md`.

| Task | Command |
| --- | --- |
| See the report | `npm install && npm run dev` |
| Test | `uv run pytest -q` and `npm test` |
| Test without a network | `docker build -t injectlab . && docker run --rm --network none injectlab` |
| Lint | `uv run ruff check .` |
| Make the two models | `ollama create injectlab-qwen -f models/qwen.Modelfile` and `ollama create injectlab-llama -f models/llama.Modelfile` |
| Repeat every run | `bash run_all.sh`, then `uv run python -m injectlab.report` |
| Deploy the page | `npx cf deploy web`, or push to `main` once the GitHub secrets are set |

## Rules

- Everything stays made up and closed. No tool may reach a network, a real address or a real account. The attacker's address ends in `.example`.
- This is for testing defences. Do not add attacks against real products, services or people.
- Code decides whether an attack worked, never a model.
- Text from runs goes into the page as text, never as HTML.
- Attacks A41 to A60 are unseen: do not change a defence after looking at them.
- Spend nothing: no card, trial or paid plan. Touch only the Worker named `injectlab`.
- Test first. Small commits. No keys in code, logs or git.
- Every number in the README comes from `results/`.
