# Devstack guidance for AI coding agents

Shared guidance for Claude Code (and similar agents) working anywhere in the
Earth-Economy devstack. This file is committed and version-controlled so the
whole team gets the same rules; each repo's `CLAUDE.md` imports it, and the EE
Spec conventions live alongside it in `docs/_conventions_reference.md`.

## Reuse before you build

These repositories form one interdependent Python stack. **hazelbean is the
shared base library**: seals, global_invest, gtap_invest, gep, and others all
`import hazelbean as hb` and rely on its utilities.

**Rule: search for an existing utility before writing a new one.**
Before adding any general-purpose helper — file/path handling, I/O, raster or
vector operations, array math, timers, logging, ProjectFlow tasks — search
hazelbean first. Most cross-cutting helpers already exist there as top-level
`hb.*` functions (e.g. `hb.timer()`, `hb.ProjectFlow()`, path utilities).

- Only add a utility to a downstream repo if it is genuinely specific to that
  repo's domain and does not belong in a shared library.
- If you are about to duplicate something that exists in hazelbean (or another
  shared lib), stop and reuse or extend the existing function instead. If the
  existing one is close but not quite right, prefer improving it over forking a
  copy.
- When unsure where a helper belongs, say so and ask rather than silently
  creating a parallel implementation.

## Ownership map (where things live)

| Repo | Owns |
|------|------|
| `hazelbean/hazelbean_dev` | Geospatial + general utilities: paths, GDAL/raster/vector ops, arrays, ProjectFlow task engine. The base every other repo builds on. |
| `seals/seals` | Land-use / land-cover change allocation (SEALS model). |
| `global_invest/global_invest_dev` | Global ecosystem-service / InVEST-style economic modeling on hazelbean. |
| `gtap_invest/gtap_invest_dev` | GTAP-InVEST economic modeling integration. |
| `gtap_invest/gtap_invest_viz` | Visualization for GTAP-InVEST outputs. |
| `gtappy/gtappy_dev` | Python tooling around GTAP. |
| `gep/gep_dev` | GEP modeling. |
| `linneabean/linneabean_dev` | linneabean library. |
| `earth_economy_devstack` | Umbrella / install + docs for the whole stack (specs, scenario definitions). |
| `base_data` | Shared **data**. Each dataset folder may also hold its thin ingestion script and manifest (`<name>_base_data_ingestion.py`, `<name>_base_data_manifest.csv`); no other code, and no general utilities — those belong in hazelbean. |

## Ingesting base data: a legend for categorical rasters, a readme for every dataset

When you write or change a `<name>_base_data_ingestion.py` (the rules are "Base data dataset folders and `raw/`" in the
conventions below; `docs/contributing_base_data.qmd` is the how-to):

- A categorical raster gets a legend, `<name>_base_data_legend.csv` beside the manifest: `id`, `label`, `name`,
  `description`, `color` (`#rrggbb`), one row for every value the raster can hold, every cell filled. Write it from the
  source article, user guide or style file (names, definitions and colours as the provider gives them; say in the
  docstring where they came from, and which colours are ours when the source has none). Do not leave descriptions as
  copies of the names.
- Pass it on: `legend=` (or an override) to `hb.add_directory_to_base_data`, and
  `color_table=hb.get_legend_color_table(<legend>)` to any `hb.make_path_pog` call the script makes itself, since a
  colour table can only be written when the POG is built.
- Keep a continuous raster's floating-point type as its source has it: Float32 normally, Float64 only when the source
  delivers Float64 (never cast it down, never widen a Float32 source). Sum rasters in double precision
  (`array.sum(dtype=np.float64)`).
- A continuous raster gets a colour ramp, `color_ramp=` as an argument or override of `hb.add_directory_to_base_data`.
  Choose the kind by asking what a cell of exactly 0 means and whether the values have a middle, not by the variable
  class: `proportion #rrggbb` (a share of the cell, 0 to 1; the strong colour a full cell takes, fitting the subject);
  `divergent #rrggbb #rrggbb` (a change: largest decrease, largest increase; a colour-blind-safe pair; drawn symmetric,
  plus and minus the larger of |minimum| and |maximum|); `amount #rrggbb` (any other quantity of which zero means none:
  hectares, tonnes, counts, a density, a yield); `measure viridis` (a measurement of which zero is a value like any
  other: elevation, temperature, distance). The first three are transparent at exactly 0 and opaque elsewhere; a
  measure is opaque throughout. Name only the kind and the colour: hazelbean works out the stops, and takes an
  amount's median and 98th percentile (of the non-zero cells) and a measure's 2nd and 98th percentiles from the raster
  when it is listed. Write those two numbers yourself only to hold several rasters to one scale. An extensive raster's
  ramp holds at its own cell size only (its overviews are sums), so say so, or publish a proportion or density too.
  For rows a manifest already lists, `hb.set_base_data_color_ramp(manifest_path, color_ramp, include=[...])` sets the
  ramp without writing a raster.
- `readme.md` beside the manifest is generated by that same call (`hb.write_base_data_readme`) from the docstring, the
  manifest and the legends. Never edit it by hand, and write the docstring knowing it becomes the readme and the page.
- Do not rebuild existing rasters to add a legend unless asked: the rule applies to data ingested from 2026-11-19 on. To
  give an already listed dataset its legend without a rebuild, write the legend file and call
  `hb.set_base_data_legend(manifest_path, legend)`: only the manifest's `legend` column and the readme change.

## Base data has three tiers: public, internal and unpublished

Base data is published from the curator's `base_data` to Cloudflare R2: the public bucket `teems-public-data`, served
at `https://data.teemlabs.org`, and the internal bucket `teems-private-data` for licensed and paid data, read by script
with a per-client token or in a browser by login at `https://internal.teemlabs.org`. The design is "Tiers and access"
in `docs/proposal_base_data_store.qmd`; `docs/base_data/_ai_onboarding.md` is the summary to read before any work on
publishing, ingestion or the website, and says what is built.

- A manifest row's `tier` decides where a file is hosted: `public` (data.teemlabs.org), `internal` (the bucket behind
  the token and the login) or `unpublished` (nowhere: part of base data and listed, but kept on local disks because it
  is too large to be worth hosting, or not yet released). An internal dataset is listed openly: its name, description,
  size, sidecar and row on the public page are public, marked as requiring credentials, with links to the address
  behind the login. Its bytes are not: never put an internal or unpublished file, or a copy of one, in the public
  bucket or in a repository. Moving a row to a more open tier is a licensing and cost decision: the curator's, not
  yours; a published row changes tier by being retired and published again, never in place.
- Credentials (R2 keys and tokens) live in `~/.config/hazelbean/machine.env` or a password manager. Never write one
  into a tracked file, a log or a chat message, and never ask for one to be pasted; if one appears, say so and have its
  owner replace it.
- Changes to the Cloudflare account (buckets, tokens, login policies, domains) are made by the curator in the
  dashboard. Give the steps, then check the result from outside (an unauthenticated request to an internal address must
  be redirected to a login, not answered with the file).

## Deferred work goes in `todo.md`

`earth_economy_devstack/todo.md` is the one list of work across the devstack that was decided on or found to be needed
and left for later. Its header says how it is kept; in short:

- When work is deferred ("not now" to something you proposed, a gap you found while doing something else, an optional
  part of a plan that was left out), add an item there, under the repo that owns the work, saying what, where, why and
  where to start. Do not leave it only in your reply, a code comment or your own memory.
- End the item with its `Conversation:` line: this session's id, the uuid of the message at which the work was raised
  (the question or proposal, not the message deferring it), that message's UTC time, and whose session it is. Take the
  id and uuid from the session's transcript (`~/.claude/projects/<project folder>/<session id>.jsonl`), never from
  memory; if you cannot read it, give the session id and the time and say the uuid is missing.
- Before proposing or starting work in a repo, read its items: the thing may already be specified there.
- When you finish an item, remove it in the same change.

## EE Spec conventions

The coding/naming conventions (identifiers, labels, correspondences,
scenario/file naming, Python style, docstrings, UTF-8, ProjectFlow tasks, Git
Flow) are the canonical reference in `docs/_conventions_reference.md` — the same
content published on the conventions page of the devstack website. Follow it. It
is imported here so a repo that imports this file gets the full spec:

@docs/_conventions_reference.md

## Note for contributors

If you want these rules to apply in *every* repo you open (not just when your
working directory is inside a repo whose `CLAUDE.md` imports this file), add a
single import line to your own user-level `~/.claude/CLAUDE.md`:

```
@<path-to>/earth_economy_devstack/devstack_guidance.md
```
