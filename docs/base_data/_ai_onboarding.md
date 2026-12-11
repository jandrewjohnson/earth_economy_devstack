# Base data store: onboarding for an AI assistant

Hand this file to a new conversation to pick up work on the Earth-Economy base data store. It summarises the design,
the code, the current state and the working rules agreed while building it (October 2026). The leading underscore
keeps the devstack Quarto site from rendering it.

Read these first, in this order; they are the authoritative versions of what is summarised here:

1. `earth_economy_devstack/docs/proposal_base_data_store.qmd`: the design, every decision and why, and the implementation order (steps A to G).
2. `earth_economy_devstack/docs/contributing_base_data.qmd`: how lab members submit data and how curators promote and publish it, including editing the website.
3. `earth_economy_devstack/docs/_conventions_reference.md`: the EE Spec conventions, especially "get_path and ref_path" and "Base data dataset folders and `raw/`".
4. `earth_economy_devstack/docs/pogs.qmd`: the POG raster specification.
5. `hazelbean/hazelbean_dev/hazelbean/base_data_processing.py`: the module docstring and function docstrings.

## The goal

Base data (shared input data for SEALS, GTAP-InVEST, global_invest and the rest of the devstack) used to live in
scattered, diverging copies: an out-of-date Google Cloud bucket, the TEEMs Google Drive, and local folders. It now has
one canonical, versioned store:

- **Cloudflare R2 is the truest source.** Bucket `teems-public-data` in the Cloudflare account
  `5df720878481d59b0cac2864b632248c` (the jandrewjohnson@gmail.com login), served publicly at `https://data.teemlabs.org`.
  An internal bucket (`teems-private-data`, for licensed and paid access) exists since 2026-11-20 and is empty but for a test image:
  read by script with a per-client token, or in a browser by login at `https://internal.teemlabs.org`. Publishing to
  it is not built (see "Current state", 2026-11-20).
- **The maintainer's local `~/Files/base_data` is the reference copy** it is published from.
- **Google Drive** becomes a submissions inbox (`NatCapTEEMs/Files/base_data_submissions/`, beside `base_data/`) and,
  later, a generated read-only mirror. The old Google Cloud bucket is abandoned, not migrated.
- **Every raster is a POG** (Pyramidal Cloud-Optimized GeoTIFF on one fixed global lattice of nested rungs).
- `p.get_path()` will eventually resolve ref paths from R2 (step D, not built).

## Vocabulary

- **Ref path:** a dataset's path relative to the base_data root, e.g. `lulc/esa/lulc_esa_2022.tif`. Lowercase, forward
  slashes, meaning in the name, never revisions (`_v2`, `_final`), never starting with `_` or `static/`.
- **Publish:** write to R2. The only operation that does. Always through `hb.publish_base_data`.
- **Promote:** move a lab member's submission from `base_data_submissions/` into `base_data/` with an ingestion script
  and manifest row. Writes nothing to R2. `hb.promote_base_data_submission` is reserved for step F and not built;
  promotion is done by hand.
- **Release:** one publication, ID `YYYY.MM.DD.N`. **Manifest**, **ingestion script**, **`raw/`**: see below.
- **Curator:** someone with R2 write credentials (currently only Justin).

## Layout

### In R2

| Key | What |
|---|---|
| `<ref path>` | Current version, at its plain path. Cache-Control `public, max-age=3600`. |
| `static/<ref path minus ext>/v<release, dots as underscores><ext>` | An archived (replaced) version, e.g. `static/pyramids/ha_per_cell_10sec/v2026_10_19_1.tif`. Skipped with `archive_previous=False`. |
| `_staging/<ref>/<sha16>.<ext>` | New bytes waiting for their release to commit. |
| `_catalogue/<ref>/<release>.json` | One entry per dataset version: files (size, sha256, md5), lattice, semantics (variable class, stats), licence, description, provenance (`source`, `code`, `promoted_from`, `published_by`, `published_at`, `note`), `previous` (with its `archive_key`). |
| `_release/<release>.json`, `_release/latest.json` | Full snapshot of every dataset's version and `dataset_sha256`; latest pointer (no-cache). |
| `index.html`, `<folder>/index.html`, `teems_logo.png` | The browsable website (max-age 300). |

Commit protocol: claim `_release/<id>.json` with `If-None-Match: *`, write catalogue entries, then compare-and-swap
`latest.json` with `If-Match <etag>`. On a 409/412 conflict, delete what this run wrote and tell the curator to rerun.
Only after the commit are staged files copied (server side) over their plain paths ("Moving into place inside R2").
The public domain doesn't expose `x-amz-meta-*`; ETag is the md5 for single-part uploads (`-N` suffix for multipart),
so readers should use `If-Match` on the ETag.

### Dataset folders in local `base_data`

```
base_data/lulc/esa/
    lulc_esa_base_data_ingestion.py    the lineage: raw/ -> POGs -> manifest. The only code allowed in base_data.
    lulc_esa_base_data_manifest.csv    one row per dataset, UTF-8 with BOM
    lulc_esa_1992.tif ... lulc_esa_2022.tif
    raw/                               input exactly as downloaded; never listed, uploaded or resolved by get_path
```

Since 2026-11-19 a new dataset folder also holds `<name>_base_data_legend.csv` for its categorical rasters (`id, label,
name, description, color`; built from the source's own documentation) and a generated `readme.md`
(`hb.write_base_data_readme`, called by `hb.add_directory_to_base_data` on every real run: the docstring, the manifest's
metadata, each legend as a table and as a QGIS colour map). The legend's colours go into the raster's header when its
POG is built and its classes onto the folder page and into the yml sidecar. Existing rasters are not rebuilt for this.
See "Base data dataset folders and `raw/`" in `_conventions_reference.md` and "Legends" in `contributing_base_data.qmd`.

Also since 2026-11-19, a continuous raster names a colour ramp in the manifest's `color_ramp` column, chosen by what its
zero means: `proportion #rrggbb` (a share, 0 to 1), `divergent #rrggbb #rrggbb` (a change, symmetric: plus and minus the
larger of |min| and |max|), `amount #rrggbb <median> <high>` (any other quantity of which zero means none; the median and
98th percentile of the non-zero cells) and `measure <viridis|magma|cividis> <low> <high>` (zero a value like any other; 2nd
and 98th percentiles). The first three are transparent at exactly 0 and opaque elsewhere. `hb.get_color_ramp_stops`,
`hb.get_qgis_color_ramp`, `hb.complete_color_ramp` (fills in an amount's or measure's numbers at listing),
`hb.get_raster_quantiles`, `hb.set_base_data_color_ramp` (rows already listed). Every continuous raster listed on
2026-11-19 was given one that day (417 rows; the ingestion scripts pass the same ramps), and
`base_data/base_data_layers.qgz` draws them.

Manifest columns: `ref_path, kind, tier, variable_class, license, units, data_source, description, code, legend,
color_ramp` (`legend` and `color_ramp` optional when reading: older manifests lack them). Public
single-file rows publish: `kind=pog` (.tif), `vector` (.gpkg) and `table` (.csv, .xlsx), since 2026-10-23; shapefiles
and `tier=internal` don't yet; `tier=unpublished` rows are listed and hosted nowhere (the three tiers: "Current state", 2026-11-20). `variable_class` is `extensive | intensive | categorical | covariate`.

Three kinds of ingestion script: (1) raw ingest living entirely in base_data (`lulc/esa`); (2) a thin call to code in
another repo (`pyramids`, calling `hb.write_ha_per_cell_pog`); (3) a bespoke move of a finished project's outputs (also
what a promoted submission usually becomes). A step whose history is unknown is a function that says so (e.g.
`ingest_cci_v2_0_7_from_raw` for ESA 1992-2015). The script's docstring is published as the folder page's About section.

A script with more than one step may be a **ProjectFlow run file** in the single-file form (`build_task_tree`,
`run_project(p)`, `__main__` guard): `lulc/esa/seals7` is the example. Being a base data script it departs from the
run-file conventions in three ways, all stated in `_conventions_reference.md` ("Base data dataset folders"): its tasks
write their products straight to the ref paths under base_data, keeping only intermediates in `p.cur_dir`; the dataset
folder is its project folder (`hb.ProjectFlow(project_dir=SCRIPT_DIR, run_mode="check")`, since 2026-11-05; before that
`~/Files/projects/<name>` via `extra_dirs`), so the task folders are `intermediate/<task>/` beside `raw/`, skipped by the
listing, the manifest walk and git like `raw/`; and its scenarios CSV
is `<name>_base_data_scenarios.csv` flat beside the script (passed to `hb.initialize_scenarios` as a full path), not in
`input_template/`, because the CSV is lineage and a dataset folder is a flat record. Decided 2026-10-20 after debate.

**`dry_run` may be a date** (`hb.resolve_dry_run`, in `base_data_processing.py`, called by all four public store
functions): a bool passes through; `"2026-10-20"` means a real run on that day or later and a dry run once it has passed,
so a script never stays armed. One log line says which.

## The code

### hazelbean (`~/Files/hazelbean/hazelbean_dev`, branch `feature_base_data_store`, UNCOMMITTED)

- `hazelbean/base_data_processing.py` (new; imported in `__init__.py`). Public:
  - `add_directory_to_base_data(source_dir, ref_folder, manifest_path, license, units, data_source, description, code=None, variable_class=None, overrides=None, include=None, include_subdirectories=True, make_pogs=True, overwrite=False, base_data_dir=None, parallel=True, n_workers=None, dry_run=True, client=None)`: places/keeps files, converts non-POGs in place (deleting originals), writes manifest rows, ends with a publish dry run.
  - `find_base_data_manifests(base_data_dir=None)`.
  - `publish_base_data_from_manifests(base_data_dir=None, manifest_paths=None, note=None, archive_previous=True, parallel=True, n_workers=None, dry_run=True, client=None, site_dir=None)`: combines manifests, statuses (`new, changed, unchanged, needs_pog, unfinished, missing_locally, unsupported, not_in_manifest`), converts, hashes, publishes; with `site_dir`, every real run rebuilds the website.
  - `publish_base_data(sources, ref_paths, note, license, units, data_source, description, code=None, archive_previous=True, parallel=True, n_workers=None, dry_run=False, client=None)`: the gate and the commit protocol.
  - `write_base_data_index_pages(site_dir, base_data_dir=None, manifest_paths=None, output_dir=None, dry_run=True, client=None)`: builds the website from templates + manifests + latest release + catalogue + `static/` listing; renders folder pages with Quarto in a temp project; uploads with `dry_run=False`.
  - `check_publication_status(source_path, ref_path)`: the store's own gate (naming rules; for .tif `hb.is_path_pog(full_check=True)`, dependencies, lattice and semantics; for .gpkg/.csv/.xlsx just files and hashes, `lattice` None). `CONTENT_TYPES` lists the publishable extensions; `_is_publishable(row)` decides a manifest row. A folder page's Resolution cell names the kind for a vector or table.
  - `resolve_dry_run(dry_run)`: bool or date to bool, see above.
  - Private helpers: `_run_each` / `_run_each_collecting_failures` (ThreadPoolExecutor, `hb.available_cpu_count() - 1` workers), `_read_manifest`, `_get_archive_key`, `_get_staging_key`, `_get_dataset_sha256`, page helpers (`_get_dataset_table_html`, `_get_docstring_html`, `_read_module_docstring`, `_get_docstring_texts`, `_get_folder_tree_html`, `_linkify`, `_format_size`, `_format_resolution`, `_natural_sort_key`, `_fill_placeholders`). Since 2026-10-21 a folder `_collections.yml` doesn't list gets its card tagline and text from its ingestion script's first docstring paragraph, and the landing page (`%%FOLDER_TREE%%` in `_landing.html`) lists every published folder as a tree; the pages name three levels: a **collection** (top-level folder) holds **datasets**, and a dataset holds **derived products**; a collection page heads its subfolder cards "Datasets", any deeper page heads them "Derived products", under the cards comes the same tree pared to that folder, and the table of a folder's rows is headed "Files" (on the pages, a dataset is a folder such as `lulc/esa`; the catalogue still calls each published file a dataset).
- `hazelbean/cloud_utils.py`: `get_r2_client` (boto3, lazy import, `max_pool_connections=64`), `get_r2_error_status`, `read_r2_json`, `write_r2_json`, `list_r2_keys`, `read_r2_object_metadata`, `upload_path_to_r2`, `copy_r2_object`, `R2TransferProgress`.
- `hazelbean/pog.py`: `get_pog_info(path)` reads stored exact statistics from metadata (GDAL's `GetStatistics(0,1)` recomputes and writes `.aux.xml` sidecars; never use it on POGs).
- `hazelbean/utils.py`: `hash_file_path` raises on errors. `project_flow.py` uses it. `setup.py`: extra `store = ["boto3"]`.
- `scripts/base_data/regenerate_pyramids.py`: columns, VRTs, match rasters and zone ids for `pyramids/`.
- Tests: `hazelbean_tests/unit/test_base_data_processing.py` (an in-memory `FakeR2`; page tests skip without Quarto), plus additions in `test_pog_spec.py` and `test_utils.py`. `hazelbean_tests/tools/utilities/manual_test_publish_base_data_r2.py` is a manual check against a throwaway bucket. Unit suite: 266 passed at last run. Run with `python -m pytest hazelbean_tests/unit/`.
- **Other people's in-progress files are also modified on this branch and must NOT be included in base-data commits:** `cog.py`, `raster_vector_interface.py`, `hazelbean_tests/integration/test_data_processing.py`, `hazelbean_tests/test_spatial_utils.py`, `hazelbean_tests/tools/utilities/manual_test_parallel.py`, `hazelbean_tests/unit/test_arrayframe.py`.

### earth_economy_devstack (`~/Files/earth_economy_devstack`, branch `main`, UNCOMMITTED)

- `publish_base_data.py`: the curator's runner (`DRY_RUN`, `NOTE`, `BASE_DATA_DIR`, `SITE_DIR` = `docs/base_data`).
- `docs/base_data/`: the website templates, `_landing.html` (custom animated landing page), `_folder_page.qmd`, `_styles.css`, `_collections.yml` (collection/folder titles and text, edited ad hoc), `teems_logo.png`; and `index.qmd` (the devstack's Base Data page, moved from `docs/base_data.qmd`, with an alias). Underscored files are ignored by the devstack Quarto build.
- Docs changed: `proposal_base_data_store.qmd`, `contributing_base_data.qmd` (rewritten), `base_data_release_notes.qmd`, `_conventions_reference.md` (dataset folders and `raw/`), `devstack_guidance.md` (ownership row for base_data), `code_standards.qmd` (link).
- `docs/_site/` is tracked in git: don't render into it when checking; render a copy in a scratch folder.

### base_data (`~/Files/base_data`, the git repo github.com/jandrewjohnson/base_data: data ignored; `*_base_data_ingestion.py`, `*_base_data_scenarios.csv` and `*_base_data_manifest.csv` tracked since 2026-11-05)

- `pyramids/pyramids_base_data_ingestion.py` + manifest: 17 `ha_per_cell_<rung>sec.tif`, 10 s to 648000 s, extensive, CC-BY-4.0.
- `lulc/esa/lulc_esa_base_data_ingestion.py` + manifest: 31 `lulc_esa_<year>.tif`, 1992-2022, categorical, ESA CCI Land Cover licence, C3S v2.1.1 for 2016 onward (doi:10.24381/cds.006f2c9a).
- `lulc/esa/seals7/lulc_esa_seals7_base_data_ingestion.py` + `lulc_esa_seals7_base_data_scenarios.csv` (added 2026-10-20): the ProjectFlow run file above. Row `esa_seals7`: `lulc_src_label=esa`, `lulc_simplification_label=seals7`, `lulc_correspondence_path=seals/default_inputs/esa_seals7_correspondence.csv`, `base_years=1992 2000 2010 2015 2017 2022`. Task `lulc_simplified_rasters` reclassifies `lulc_esa_<year>.tif` with `hb.reclassify_raster_hb` (uint8, ESA 0 stays 0) then `hb.make_path_pog(variable_class="categorical")` to `lulc_esa_seals7_<year>.tif`, the same maps SEALS' `lulc_simplifications` task makes and searches base_data for; task `lulc_simplified_base_data_listing` calls `hb.add_directory_to_base_data` with `include=["lulc_esa_seals7_*.tif"]` and writes `lulc_esa_seals7_base_data_manifest.csv` in that folder. Licence and source are the ESA strings carried over, with the correspondence ref path appended. A second correspondence or year set is a second CSV row. The manifest exists only once the script has had a real run.
- `lulc/esa/seals7/convolutions/{2015,2023}/`: 28 `convolution_esa_seals7_<year>_<class>_gaussian_{1,5}.tif`, 78 GB, Float32 covariate POGs produced by some SEALS run, **not listed in any manifest and not published**. Their parents (per-class binaries) are not in base_data, and `lulc_esa_2023.tif` doesn't exist anywhere in the store. Binaries and convolutions are the next derived datasets to add, as their own manifest rows; the seals chain is `lulc_esa_<year>` -> `lulc_esa_seals7_<year>` -> `binaries/<year>/binary_esa_seals7_<year>_<class>.tif` (7 classes: urban, cropland, grassland, forest, othernat, water, other) -> convolutions, all in `seals/seals/seals/seals_generate_base_data.py`.

## Current state (2026-10-20)

- Releases: `2026.10.19.1` (17 pyramids, "Initial pyramid population.") and `2026.10.20.1` (adds 31 ESA maps; 48 datasets, about 10.6 GB).
- The website is live at https://data.teemlabs.org, with a Cloudflare URL Rewrite rule ("Folder index pages") on the `teemlabs.org` zone (Rules → Overview): expression `http.host eq "data.teemlabs.org" and ends_with(http.request.uri.path, "/")` → dynamic path `concat(http.request.uri.path, "index.html")`. Until 2026-10-21 it listed four fixed paths, so the nested `lulc/esa/seals7/` page returned 404 though its `index.html` object existed; any new folder page now needs nothing in Cloudflare.
- Credentials: `~/.config/hazelbean/machine.env` (`HB_R2_ACCOUNT_ID`, `HB_R2_ACCESS_KEY_ID`, `HB_R2_SECRET_ACCESS_KEY`). Never print or commit them.
- 2026-10-21: the user ran the seals7 ingestion and published release `2026.10.21.1` (54 datasets; its note is still "Adding ESA CCI", carried over). The pages rebuilt. Then (this session) page discoverability: docstring-derived card text and the landing-page folder tree (hazelbean + `_landing.html` + `_styles.css`, uncommitted); the pages must be rebuilt (`hb.write_base_data_index_pages(site_dir, dry_run=False)` or any real publish) to show it.
- 2026-10-20, later: the seals7 run file and `hb.resolve_dry_run` were added (see above) and `seals7/pog_dir_recursively.py`, a stray converter, deleted. Verified with a harness (`run_project` with `dry_run=True`: six years planned, nothing written) and a clipped-window reclassification that matched the rules cell for cell; the hazelbean unit file passed (38 tests). The user was about to run the real ingestion; check whether `lulc/esa/seals7/lulc_esa_seals7_<year>.tif` and the manifest now exist, and whether a release after `2026.10.20.1` includes them. The run file's `__main__` sets `p.dry_run = "2026-10-20"`, so it reverts to a dry run from 2026-10-21.
- `contributing_base_data.qmd` documents the run-file form and the date form of `DRY_RUN` (also uncommitted).
- 2026-10-22: `cartographic/ee` got its ingestion script (`cartographic_ee_base_data_ingestion.py`; the docstring is the
  record of the OpenStreetMap-derived geometry, the ODbL licence and the GADM crosswalk; the OSM build script is not
  available, and `ee_processing/` is an earlier, different construction) and a 6-row manifest: `ee_r264_ids.tif`,
  `eemarine_r566_ids.tif` (categorical POGs, 10 s) and the two correspondence geopackages with their CSVs (listed, but
  `unsupported` until the store publishes vectors and tables). Published in releases 2026.10.22.1 (under the old `_10sec`
  names) and 2026.10.22.2 (renamed); on 2026-10-23 the two `_10sec` objects, their catalogue entries and their rows in
  both release snapshots were deleted by hand (the store has no retire mechanism; a retiring design was built and
  reverted the same day as over-engineering while the site has no users) and the pages rebuilt. `ee_r250_ids.tif`
  (ee_r264 reclassified to ISO3 numeric codes by the script's `write_r250_zone_ids`) is listed by the script but not
  yet built or published. The standalone coarser id rasters were
  dropped (the POG overviews are the coarser rungs; regenerate_pyramids.py no longer writes zone ids) and the `_10sec`
  suffix was removed from single-POG names: a rung suffix only where separate files exist at several rungs
  (`_conventions_reference.md`, "Pyramid resolutions are expressed in arcseconds"). The user deletes the old coarse
  files and the displaced copy themself. `gadm/` is unlisted and GADM-licensed.
- 2026-10-27 to 2026-10-30: the `osm` collection (OpenStreetMap extracts). Code in `linneabean/linneabean_dev/linneabean/osm/`
  (themes: `osm_themes.csv`, `osm_theme_rules.csv`, `osm_themes.py`; products: `osm_products.py`; tasks: `osm_tasks.py`;
  what is in each theme: `osm_themes_readme.md`). The run file is `base_data/osm/osm_base_data_ingestion.py` with
  `osm_base_data_scenarios.csv` (one row per region: `region_label, arcseconds`, plus `region_source=osm_boundary`,
  `region_query`, `search_bbox` for a region that is not an ee_r264 label). A region folder `osm/<region>/` holds
  `osm_<region>_region.gpkg`, `theme_vectors/` (47), `product_vectors/` (10), `derived_rasters/` (8) and its manifest;
  `osm/<region>/osm_<region>_base_data_ingestion.py` is a thin entry point whose docstring is the folder page's About
  section (the pages look for `<manifest stem>_base_data_ingestion.py`). The planet GeoParquet (204 GB, build 2026-10-27) is
  in `osm/raw/`. The user published Rwanda and Saint Paul, Minnesota as release `2026.10.30.1` (132 files; its note still
  says "Adding EE region correspondence", carried over). `_collections.yml` has entries for `osm` and every region folder.
- 2026-11-05: the lineage is tracked in the base_data git repo (github.com/jandrewjohnson/base_data; its `.gitignore` now
  un-ignores `*_base_data_scenarios.csv` and `*_base_data_manifest.csv`; the data stay ignored). `lulc/esa` and `pyramids` became
  ProjectFlow run files (tasks `lulc_esa_cci_maps`, `lulc_esa_c3s_maps`, `lulc_esa_base_data_listing`; `ha_per_cell_pogs`,
  `pyramids_base_data_listing`) with a scenarios CSV beside each and a dated `dry_run` like the other run files;
  `cartographic/ee` is the one flat script left. The OSM run file moved up to `osm/osm_base_data_ingestion.py` with
  `osm/osm_base_data_scenarios.csv` (`osm_processing/` is gone; the region manifests' `code` column names the old path until
  the next real run). `lulc/glc_fcs30d` got its run file (Zenodo record 15063683, GLC_FCS30D v2: `raw_zips`, `raw_tiles`,
  `annual_tiles`, the per-year tiles going to `intermediate/annual_tiles/<year>/` because the native grid is not a rung; its
  real run finished 2026-11-05, 3,844 tiles, 115 GB), and its v1 scripts moved to `v1/`.
- 2026-11-05, later: every base_data run file (lulc/esa, seals7, glc_fcs30d, osm, pyramids) now uses its own folder as
  `project_dir`; the old `~/Files/projects/<name>` folders were moved (glc_fcs30d's 112 GB of per-year tiles, osm's match
  grids) and removed, `intermediate/` is gitignored in base_data and skipped by `hb.add_directory_to_base_data` and
  `find_base_data_manifests` (`INTERMEDIATE_FOLDER`). glc_fcs30d gained `annual_pogs` (VRT per year, `hb.make_path_pog`
  at 1 arcsecond, categorical) and a listing task; its CSV lists only 2022 for now.
- 2026-11-06 to 07: glc_fcs30d's first global build (a mode resample of a VRT over the raw tiles, 9 h) showed source
  defects (every tile 0.75 cell too wide with a static padding row and column; E50N35/E50N30 a half cell off, E50N35's
  padding 255; a quarter-cell lattice offset per 5 degrees; 164 of the missing tiles hold land; a 59-row zero strip at
  25N in E50N30) and a latent hazelbean bug (warp_raster_hb invented a nodata of 255 for Byte and rewrote 255 to 254;
  fixed, with a unit test). The run file now builds a 1-arcsecond tile set per year (`annual_subpogs`: per source tile,
  padding dropped, nearest neighbour onto its exact 5-degree box, every filled cell 0/250 taken from the ESA map of the
  year through `esa_glc_fcs30d_correspondence.csv`; `esa_fill_subpogs`: the 1631 boxes of the globe the record has no
  tile for, from ESA alone, including the bands north of 80N and south of 60S), in a process pool, then `annual_tilesets`
  (global VRT, `hb.is_path_pog_tileset`) and `annual_pogs` (`hb.make_path_pog` from the VRT, a copy plus overviews). The
  product holds no filled value and carries the legend's palette (`hb.globals.glc_fcs30d_colors`, `make_path_pog`'s new
  `color_table`); its intermediates are written in the task folder (`intermediate_dir=p.cur_dir`), which is now a
  convention ("A task's intermediate files go in its `p.cur_dir`, not in temp space").
- 2026-11-07, later: the 2022 POG was rebuilt that way (tiles 35 min on 16 cores; the global step 3.5 h single-core:
  translate 47 min, nodata pass 70 min, stats and overviews 1 h, COG copy 70 min). For the 20-year record hazelbean gained
  `hb.write_pog_from_pog_tileset(vrt, output, color_table=, intermediate_dir=)`: for a globe-covering POG tile set it reads
  the tiles once into a GeoTIFF (threaded DEFLATE: `NUM_THREADS=ALL_CPUS` is now in `PRECOG_GTIFF_CREATION_OPTIONS_LIST`
  and the COG copy), combines the tiles' exact statistics, copies the tiles' overview levels in and aggregates the coarser
  levels from them, then the COG copy: two threaded passes instead of four. The run file's `annual_pogs` uses it, building
  `p.num_parallel_years` (4) years at once in a process pool and keeping a year whose POG exists. Found on the way, in
  every POG built before: GDAL's internal `BuildOverviews(method, levels)` leaves the smallest levels unwritten (all nodata)
  once a factor is large against the raster (the 2 x 1 top of `lulc_glc_fcs30d_2022.tif`; the 4 x 2 and 2 x 1 tops of
  the ESA POGs; the 5 x 5 and 1 x 1 tops of the 1-arcsecond subpogs). hazelbean now regenerates each level from the one
  before it with `gdal.RegenerateOverview` (`_regenerate_overviews_in_cascade`), with `GDAL_OVR_CHUNKYSIZE` a multiple
  of the factor (RegenerateOverview otherwise mis-aggregates the blocks straddling its read chunks), which writes them
  all; existing POGs keep the defect until rebuilt, and `write_pog_from_pog_tileset` refuses tiles whose copied levels
  hold nodata.
- 2026-11-07, evening: 2010, 2015 and 2020 built through the new route (three POGs in 28 minutes together). The run file
  then dropped the `annual_tiles` stage (the year's band is read out of the raw stack inside `write_subpog`, which is
  faster and saves 28 GB a year), takes the five-year stacks for 1985/1990/1995 (ESA 1992 fills 1985 and 1990), skips a
  year whose POG exists everywhere (`p.years_to_build`) and deletes a finished year's subpogs and VRT, since 26 years of
  them (650 GB) would not fit beside the products. All 26 years are in the CSV; the 22 remaining started that evening.
- 2026-11-08 to 09: all 26 GLC_FCS30D years built (23 h in all; 22 POGs in 3.4 h four at a time) and verified. Publication
  of a subset set up, not launched: the scenarios CSV gained `public_years` (1990 2010 2022); the listing task lists those
  with tier public and the rest private (`hb.add_directory_to_base_data` overrides accept `tier`; a private row is listed
  and reported as unsupported by publishing, never uploaded); the manifest's description carries the method, the legend
  and the provenance and says every year is available from the TEEMs internal base data on request; `_collections.yml`
  has the lulc/glc_fcs30d entry; `publish_base_data.py` carries the NOTE with DRY_RUN left as a past date.
- 2026-11-09: geometamaker yml sidecars. `linneabean/metadata.py` (`describe_dataset`, `write_sidecar`, `base_data_sidecar_fields`,
  `publish_base_data_sidecars`) builds `<ref path>.yml` for every published dataset from its manifest row, its catalogue
  entry (version, release, hashes, provenance, lattice, semantics, previous version) and the file's header, pointing at
  the public URL (uid = sizetimestamp hash of size, published_at and URL, so it is stable per version), and uploads those
  whose sha256 differs from the one served; `publish_base_data.py` calls it after `hb.publish_base_data_from_manifests`
  (`CONTACT` there). The sidecars sit beside the local files on a real run (`NOT_DATA` now skips `.yml`), outside the
  catalogue and the release; the folder pages link them only from the description (per row, or once when shared). It is
  the format the Natural Capital Alliance data hub ingests (`create-or-update-dataset.py` in their CKAN repo), so our
  files can be listed there unchanged; their ingest only hashes URLs on their own bucket, so ours would arrive without
  size or hash until they extend it. Tests: `linneabean/tests/test_metadata.py`. hazelbean imports nothing from
  linneabean: the dependency runs the other way, which is why the step lives in the script.
- 2026-11-09, later: folder pages reordered: Metadata (shared fields and the file table, whose last column links each
  file's yml) first, then the subfolder cards and tree, then Processing steps (the docstring as Markdown through
  `_get_docstring_markdown`, no longer an HTML box); cards show the first three sentences of a folder's text
  (`_first_sentences`), its page the whole text.
- 2026-11-19 to 20: the private tier's Cloudflare side. Decided: one private bucket with two ways in (the proposal's
  "Tiers and access" has the design and the reasons; `todo.md`, under hazelbean, has the nine-step plan and what is
  left). The user set it up in the dashboard, step by step: bucket `teems-private-data` (`r2.dev` URL off); Zero Trust
  on the free plan, team domain `internal-teemlabs-data.cloudflareaccess.com`; a self-hosted Access application on
  `internal.teemlabs.org` with the policy "Initial" (Allow, Include Emails: the curator only; login by emailed code);
  that hostname connected to the bucket as a custom domain; a read-only Account API token scoped to the bucket, the
  curator's test token. Checked: `curl -sI https://internal.teemlabs.org/test-image.png` answers 302 to the login page
  (it answered 200 with the file while the application did not exist yet, the domain having been attached first: the
  application must come first), and `gdalinfo /vsis3/teems-private-data/test-image.png` read the image with
  `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ENDPOINT=<account id>.r2.cloudflarestorage.com`,
  `AWS_REGION=auto` and `AWS_VIRTUAL_HOSTING=FALSE` set. Not done: whether the curator's write token
  (`HB_R2_*` in `machine.env`) covers the new bucket; publishing `tier=private` rows (`BUCKET` is one constant in
  `base_data_processing.py`); client tokens and Access groups; the client instructions; the private pages. Cloudflare
  account changes are the user's to make: say what to click and check the result from outside, never ask for a secret
  in chat. Prices checked the same day: R2 Standard $0.015 per GB a month with free egress, cheaper than Google Cloud
  Standard ($0.020); Google's cold classes are cheaper to hold but one download costs about a year of the saving, so the
  private tier stays on R2.
- 2026-11-21, last: the readme's information inside each raster, at the user's request. `hb.set_pog_metadata(pog_path,
  metadata, intermediate_dir)` (pog.py) adds metadata items to a finished POG by copying it, setting them on the copy
  (which breaks the copy's COG layout, as GDAL warns) and running the copy through `_copy_to_cog` over the original:
  cells, overviews, statistics, nodata and colour table unchanged, bytes changed; a no-op when the items are already
  there. `hb.get_base_data_raster_metadata(manifest_path, row)` builds the items (`BASE_DATA_*` and three `TIFFTAG_*`),
  `hb.embed_base_data_metadata(manifest_path, include, tiers=("unpublished",), dry_run=True)` applies them to listed
  rows of kind `pog`, and `add_directory_to_base_data` calls it for the rows it adds (any tier: not yet published).
  The user chose "new and unpublished only": the 78 public POGs were not rewritten, since that would mean republishing
  89 GB. Done that day: every unpublished POG outside `lulc/glc_fcs30d` and `lulc/worldcover`; of those two (about 680 GB)
  only GLC 1985 was done before the user stopped the run, see `todo.md`. Test: `test_a_new_raster_takes_its_metadata_into_its_header_and_stays_a_pog`.
- 2026-11-21, later still: `base_data/base_data_layers.qgz` has a builder with a home,
  `hazelbean/hazelbean_dev/scripts/base_data/build_base_data_qgis_project.py` (the first one lived in a session's
  scratch folder and was recovered from that session's transcript). Run with the devstack's Python; it reads the
  manifests, legends and `hb.get_color_ramp_stops`, then runs itself under QGIS's own Python (headless, QGIS's
  environment set in `run_under_qgis`) with the layers on stdin, since neither Python has the other's modules. Groups
  mirror the ref path folders, every layer is off, and each layer's QGIS metadata holds the manifest row (title,
  description, units, class, tier, legend, colour ramp, code, licence, source). Rebuilt that day: 1,105 rasters (86
  with a legend, 1,014 with a ramp) and 260 vector layers; tables are left out. Rerun it after an ingestion.
- 2026-11-21, later: the readme's generated-by note ("This file is generated by `hb.write_base_data_readme` from ...
  Do not edit it ...") moved from under the summary to the last line of the readme, after the processing steps, at the
  user's request: what the folder holds comes first. One block moved in `write_base_data_readme`; the page follows since
  it is the readme rendered. All 24 readmes and pages were regenerated; 23 changed in that only, and `forests/gmw` also
  picked up a docstring edit made after its readme was last written.
- 2026-11-21: `readme.html` with every readme, at the user's request (a folder ingested after the last publish had a
  readme and no page). `hb.write_base_data_readme` now ends by calling `write_base_data_readme_html(manifest_paths=[its
  manifest])`, so `add_directory_to_base_data`, `set_base_data_legend` and the colour ramp setter all write the page; no
  ingestion script changed. `site_dir` became optional and defaults to the new module constant `SITE_DIR`
  (`~/Files/earth_economy_devstack/docs/base_data`); with no templates there, or no Quarto, the page is skipped with a
  log line. One Quarto render per readme adds a few seconds to a real run. The tests set `SITE_DIR` to a missing folder
  (autouse fixture `no_site_templates`) so only `test_writing_the_readme_writes_its_page` renders. `publish_base_data.py`
  still renders every folder after a real publish.
- 2026-11-20, later: `readme.html`. `hb.write_base_data_readme_html(site_dir, base_data_dir=None, manifest_paths=None)`
  renders each dataset folder's `readme.md` through `_folder_page.qmd` and `_styles.css` (one Quarto project, a numbered
  folder per readme, `embed-resources`) and writes `readme.html` beside it: the readme's text as the body, the site's
  root-relative links rewritten to `https://data.teemlabs.org/`, breadcrumbs unlinked below the site (the folder may be
  unpublished), a swatch before every `#rrggbb` in backticks, no release in the footer. It returns nothing and logs when
  Quarto is missing. `publish_base_data.py` calls it after a real run only (a dry run writes nothing); all 19 readmes
  were rendered by hand that day. `README_HTML_NAME` is in `NOT_DATA`; the `base_data` `.gitignore` already ignores
  `*.html`. `_styles.css` gained rules for plain Markdown tables (`.page table:not(.datasets)`), which the site's
  docstring tables get too at the next page build. Test: `test_the_readme_is_rendered_as_a_page_beside_it`.
- 2026-11-20: three tiers in the manifest, at the user's request: `public`, `internal` (the bucket behind the token and
  the login, called private until now; the bucket keeps the name `teems-private-data`) and `unpublished` (part of base
  data and listed, but hosted nowhere because of its size, living on hard drives: most GLC_FCS30D years). Built:
  `TIERS` in `base_data_processing.py`; `add_directory_to_base_data` reports a tier outside it as a problem;
  `publish_base_data_from_manifests` raises on one, gives an unpublished row the status `unpublished` (counted in the
  log, not named) and an internal row `unsupported`, since nothing publishes to the internal bucket yet. All 482 rows
  that said `private` (14 manifests) now say `unpublished`, which changes nothing about what is hosted; most of them
  are not large and were only being held back (CROPGRIDS, HydroSHEDS, GLW4 and others), so each still needs the
  user's decision: `public`, `internal`, or stay. The four ingestion scripts that set the tier (glc_fcs30d, worldcover,
  gleam3, glw4) now write `unpublished`. Entries above this one say private where they mean what was true then.
- 2026-11-20, later: retiring. `hb.retire_base_data(ref_paths, note, remove_archived=False, site_dir=None,
  base_data_dir=None, dry_run=True, client=None)` withdraws published datasets: it commits a release whose `datasets`
  leaves them out (and names them under `retired`), then deletes their files, yml sidecars and the pages of folders left
  with nothing published, and rebuilds the pages when given `site_dir`. Catalogue entries stay. Run from
  `earth_economy_devstack/retire_base_data.py`. Test: `test_retiring_a_dataset_drops_it_from_a_new_release_and_deletes_its_files`.
  Why: `forests/global_forest_management/forests_global_forest_management_2020.tif` (an earlier 3-arcsecond build,
  renamed and rebuilt locally after release 2026.11.17.1) was deleted from the bucket by hand at the user's request,
  with its sidecar and folder page; it was retired in release 2026.11.20.1 the same day (196 datasets remain). It was
  the only published file under `forests/`, so the site has no forests collection until one is published.
- 2026-11-20, later: the `crops` collection, at the user's request: release 2026.11.20.2 publishes
  `crops/cropgrids/cropgrids_dominant_crop_2020.tif` and `cropgrids_crop_mix_2020.tif` only (198 datasets now). Its
  ingestion script gained the legend writer (`write_crop_class_legend`: 248 classes, names and FAOSTAT items from
  `raw/CODES.zip`, colours ours), makes the two maps categorical POGs in place, lists them as public and writes
  `tier="unpublished"` for the 346 per-crop POGs. `_collections.yml` has `crops` and `crops/cropgrids`. The run
  uploaded 75 yml sidecars, most of them for datasets whose legend or ramp text had changed since the last publish.
- 2026-11-20, evening: the internal tier is published to, with one catalogue for both tiers (the user's design: all
  files listed on the public pages, internal ones with their description and a note that they need credentials; later
  the unpublished ones as available on request, and perhaps a free allowance by size, which needs a Worker). Built:
  `BUCKETS` and `URLS` in `base_data_processing.py`; `publish_base_data(..., tier="public")` sends a dataset's staged
  file, plain path, tiles and archived versions to its tier's bucket and writes the tier into its catalogue entry and
  into the release's `datasets` (an entry without one is public); `publish_base_data_from_manifests` publishes
  internal rows and reports `tier_changed` for a row listed on another tier than it is published on;
  `write_base_data_index_pages` links an internal file to `https://internal.teemlabs.org/<ref path>` with a
  "requires credentials" pill (`.pill.credentials` in `_styles.css`); `retire_base_data` deletes from the tier's
  bucket; `linneabean/metadata.py` gives an internal file's sidecar the internal address. Releases, catalogue, sidecars
  and pages stay in the public bucket. Tests: `test_an_internal_row_is_published_to_the_internal_bucket_and_recorded_in_the_one_release`,
  `test_an_internal_file_is_listed_on_the_public_page_as_requiring_credentials`; `FakeR2` has a second bucket. First
  use: `forests/gmw` (six rows, a trial). Not built: `get_path` reading the internal tier, unpublished rows on the pages.
- 2026-12-03: the old Google Cloud bucket (`gtap_invest_seals_2023_04_21`, 181 files, 29 GB) was inventoried and the
  user chose to bring over only what adds value: `seals/static_regressors` and the LUH2 NetCDFs. Release `2026.12.03.1`
  (223 datasets). Built: a `netcdf` kind (`.nc` in `KINDS_BY_EXTENSION` and `CONTENT_TYPES`; taken as it is, files and
  hashes only, like a vector; test `test_a_netcdf_file_publishes_as_it_is`), the one exception to "every raster is a
  POG", for provider files of many variables and years that models read directly. `luh2/luh2_base_data_ingestion.py`
  (flat) lists the eight v2.1f states files under `luh2/raw_data/<scenario>/`, their names put in lower case for the
  ref path rule (SEALS still names them with capitals: `todo.md`, seals). `seals/static_regressors/
  seals_static_regressors_base_data_ingestion.py` (flat) lists the fifteen regressors of the SEALS 2.0 calibration with
  sources from the manuscript's Table S1, two legends and ramps; how each was made was never recorded and the script
  says so. Eleven went out in that release. `precip_mm`, `temperature_c`, `strict_pa` and `carbon_aboveground_mg_per_ha` (renamed
  from `..._Mg_...` for the ref path rule) were first held back as `unpublished` over their sources' terms; the user then
  said he had heavily edited all four, and had them published the same day (release `2026.12.03.2`) described as created
  by the SEALS authors using the authors' internal data, as temporary copies that will come down (`hb.retire_base_data`). NetCDF files get no yml
  sidecar yet (`todo.md`, linneabean). Everything else in the old bucket was left behind on purpose.
- Pending for the user: create `NatCapTEEMs/Files/base_data_submissions/` on Drive and move the old `base_data/submissions/` contents there; upload the pages once more to pick up the latest footer links; commit both repos.
- 2026-12-03, later: `p.get_path` reads the store and no longer reads Google Cloud (Justin: the bucket will be retired).
  Its last root is now `hb.download_base_data(ref_path, destination_path)` in `base_data_processing.py`: the latest
  release is read once per process over plain HTTPS (no credentials); a ref path it holds on the public tier is
  downloaded to `base_data_dir` under a `.download` name, checked against the catalogue's sha256 and moved into place.
  Skipped with a reason in the not-found message (`hb.describe_base_data_store_miss`): a ref path the release does not
  hold, an internal dataset, a `.vrt` tile set, the store unreachable (logged once; the run goes on). There is no
  Google fallback, so ref paths only the old bucket held (`seals/default_inputs/`, `gtappy/aggregation_mappings/`,
  `cartographic/gadm/` and the rest left behind on purpose) now come only from a local or shared root.
  `p.input_bucket_name` and `p.data_credentials_path` are still set by run files and ignored. Still pointing at Google
  and untouched: `hb.download_google_cloud_blob`, `cloud_utils.download_bucket_refpath` (called from
  `raster_vector_interface.py`) and direct calls in gtap_invest and gtappy run files. With this, the LUH2 names SEALS,
  gtap_invest and `hazelbean/config.py` use were put in lower case, and SEALS lower-cases a static regressor's label
  when it builds its path. Nothing committed.
- 2026-12-03, last: release `2026.12.03.3` adds the five files the remaining Google-download call sites ask for and
  the store did not hold: `pyramids/countries_iso3.gpkg` (a row added by `pyramids_base_data_ingestion.py`) and four
  tables of `seals/default_inputs` (new `seals_default_inputs_base_data_ingestion.py`; the folder's other files are
  left unlisted). Justin's call: config tables get the light treatment (a row and a sentence each), not a bucket
  upload outside the manifests. Known gap: `default_global_coefficients.csv` names
  `seals/static_regressors/carbon_above_ground_mg_per_ha_global.tif`, a Byte raster that is not published and differs
  from the published `carbon_aboveground_mg_per_ha.tif`. The call sites themselves (gtap_invest run files,
  `raster_vector_interface.py`, the `cloud_utils` helpers) still call Google; replacing them with `get_path` is agreed
  in principle and not done.
- 2026-12-03, end of day: release `2026.12.03.4` adds `seals/static_regressors/carbon_above_ground_mg_per_ha_global.tif`,
  the Byte carbon layer the default coefficients name (Justin: publish it so the table works as written), as a
  sixteenth static regressor, authors' internal data, temporary. Listing it showed that `is_path_pog_overview_conformant`
  asked integer intensive overviews to equal the rounded recomputation exactly, which a correctly written Byte POG cannot
  meet (a level is written from unrounded sums carried up from the base and checked against the rounded level below);
  the check now allows 1 for integer rasters. The Google downloads are gone from live code: the loops in gtap_invest
  (`project_aoi`, `run_cwon_fast.py`, `run_habitat_ca.py`, `run_habitat_quebec.py`) and `vector_super_simplify` in
  hazelbean call `get_path`; `download_google_cloud_blob` (hazelbean and its seals duplicate) and
  `download_bucket_refpath` / `download_gdrive_refpath` are deleted. Archived run files that import them are left as
  they are. Not run end to end: the gtap_invest run files.

## Not built yet (see the proposal's implementation order)

- C1: read-only status tool (local hashes vs Drive md5s vs catalogue). Proposed, deferred.
- D, the rest: `get_path` reads the store since 2026-12-03 (see the log above), but only whole public files of the latest release. Not built: lock files (a project pinned to a release), tile sets (a `.vrt` with its tiles), the internal tier by token.
- E: `rung=` / `subset=` window reads into `base_data_cache/`, size guard; tileset, class_stack and zone_set datasets.
- F: Drive mirror, `get_path` resolving `base_data_submissions/…` refs and redirecting promoted ones, `hb.promote_base_data_submission`. Until then contributors use `prepend_possible_dirs=[~/Files]`.
- G: internal tier. The bucket and both ways in exist (2026-11-20); publishing to it, the client instructions and the
  internal pages do not. The plan is the internal-tier item in `todo.md`.
- Publishing a metadata-only change (bytes unchanged → stays `unchanged`, catalogue keeps old metadata).
- Recording a derived dataset's parent in the catalogue's `depends_on` (the gate derives it only from a POG's denominator). Proposed as an optional `depends_on` manifest column; deferred.
- seals7 binaries and convolutions as manifest rows (see the base_data section); a `_collections.yml` entry for `lulc/esa/seals7` once it publishes.
- Automatic release notes.

## Working rules for this user (Justin Johnson, jajohns)

- **Environment:** `conda activate env1` for everything; ignore env names hardcoded in repo files.
- **Write only inside the folders loaded in the workspace**; never edit archived paths (`old`, `archive`, `deprecated`, `bak`, `legacy`...) or `external_repos/`. hazelbean owns general utilities; base_data holds only thin ingestion scripts and manifests.
- **The user runs real publishes and real ingestions.** Use `dry_run=True` when testing, and call functions directly with `dry_run=True` rather than running a user's script. **Re-read any file the user may have edited before running it** (an ingestion script was once run for real because its `DRY_RUN` had been flipped to `False`).
- **Don't commit unless asked.** End commit messages with the attribution lines the harness specifies.
- **Simplicity:** the user pushes back on over-engineered code. Reuse hazelbean functions (search first), avoid single-use abstractions, keep private helpers few, and build only what was asked; optional ideas are listed, not built.
- **Ask before deciding things that are the user's**: names, where things live, licensing text. Present options with a recommendation.
- Threads, not processes, for parallelism (macOS spawn would re-run flat scripts).
- POGs declare the per-type nodata value but no cell holds it; exact statistics are stored in metadata.
- **To test a run file, don't run it**: import `run_project` from the file, construct the ProjectFlow in a scratch `project_dir`, set `p.scenario_definitions_filename` and `p.dry_run = True`, and call `run_project(p)`. (The seals7 file locates its CSV from its own `__file__`, so the harness being the calling script doesn't matter.)
