# skills/

Agent skills for depop-autolist. Each skill is a self-contained folder with instructions, reference assets, examples, evals, and scripts for a specific task.

## Skills

| Skill | When to use |
|-------|-------------|
| `depop-form/` | Filling and submitting the Depop listing form — any time a listing is being posted |
| `depop-search/` | Searching Depop for similar listings to optimize price, title, and hashtags — runs before every post |

## How skills work

Each skill folder contains a `skill.md` entry point. Read that file first. It describes what the skill does, what inputs it expects, and points to the subfolders for detailed instructions, reference material, and scripts.

Skills are the source of truth for their domain. If there is a conflict between a skill and other code in the repo, the skill takes precedence — it contains more recent, verified information.

## depop-form

**Read `depop-form/skill.md` before posting any listing.**

The Depop form is a React app with custom combobox components and non-obvious selectors. The skill contains:
- The correct selector for every field (sourced from live DOM capture)
- All valid dropdown values for every field (conditions, categories, colors, package sizes)
- The interaction pattern for all 8 custom combobox dropdowns
- Step-by-step form flow including React onChange handling
- Verified failure modes with root causes and fixes
- A canonical poster implementation in `depop-form/scripts/poster.py`
