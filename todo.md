# Devstack todo

Work that was decided on, or found to be needed, and deliberately left for later. One list for the whole devstack, so
deferred work is in one place rather than in chat logs, code comments or anyone's memory.

How it is used:

- **Add an item when work is deferred**, at the moment it is: "not now" to a proposed change, a gap found while doing
  something else, an optional part of a plan that was left out. An item says what is to be done, in which repo, why, and
  where to start (files, functions, the doc section that specifies it), so that someone who was not there can pick it up.
- **Items are grouped by the repo that owns the work** (the ownership map in `devstack_guidance.md`), newest first within a
  group, each dated with the day it was added.
- **Priority is the marker at the start of the item**, by the conventions' rule that more O's mean lower priority:
  `todo` (standard), `todoo` (lower), `todooo` (lowest).
- **An item that came out of a Claude Code conversation ends with a link to the point where it came up**: a
  `Conversation:` line giving the session id, the uuid of the message at which the work was raised (the question or
  proposal itself, not the later message that deferred it or the one that wrote the item) and that message's UTC time.
  `claude --resume <session id>`, run from the folder the session was started in, reopens the conversation; the
  message is the entry with that `uuid` in the transcript `~/.claude/projects/<project folder>/<session id>.jsonl`, and
  the time finds it by eye. A transcript exists only on the machine of the person who had the conversation, so the
  line also names them, and the item must still stand on its own without it.
- **Remove an item when it is done**, in the same change that does it. The file lists only open work; git history is the
  record of what was finished.
- It is not a bug tracker or a design document. A bug gets fixed or gets a GitHub issue; a design gets a proposal page in
  `docs/`, and its item here points to it.

## base_data

- **todoo (2026-11-19): give the builder of `base_data/base_data_layers.qgz` a home.** The QGIS project of every listed
  layer (legends and colour ramps applied) was built by a script run with QGIS's own Python, which exists only in a session
  scratch folder; it reads the manifests and, for the ramps, a JSON of `hb.get_color_ramp_stops` written beforehand, since
  QGIS's Python has no hazelbean. Decide where it lives (base_data holds only ingestion scripts; `hazelbean/scripts/base_data/`
  is the likely place) and rewrite it there, so the project can be rebuilt after an ingestion. The colour ramps themselves
  are done: all 417 continuous rows have one, and the ingestion scripts pass the same.
  Conversation: session `7e2be746-7f43-4de2-a2b3-d4a91cf7c458`, message `b8ad0e0b-8a78-4c6a-8e62-fac01ecfe673`
  (2026-11-19 12:28 UTC; jajohns, started in `~/Files`).
- **todoo (2026-11-20): `grasslands/gpw/raw/` holds a 95 GB raster with no ingestion script.** The Global Pasture Watch 2022
  probability of natural and semi-natural grassland at 30 m (`gpw_nat.semi.grassland_rf.med.filt_p_30m_20220101_20221231_go_epsg.4326_v2.tif`,
  downloaded 2026-11-16) sits in `raw/` with no script, manifest or readme beside it, and where it came from is recorded
  nowhere. Its grid is the 9-10 arcsecond side rung, aligned (0.00025 degree cells, origin -179.0005, 76.0005; Byte,
  nodata 255), so it can be made a POG without resampling. To do: find the record it was downloaded from (Global Pasture
  Watch grassland v2, Zenodo), then `grasslands/gpw/gpw_base_data_ingestion.py` in the style of
  `lulc/worldcover/lulc_worldcover_base_data_ingestion.py` (tiles, then one POG), as a proportion with a colour ramp. The
  cultivated grassland layer of the same product is not downloaded.
  Conversation: session `7e2be746-7f43-4de2-a2b3-d4a91cf7c458`, message `bd61182f-7271-4d25-94be-1fc7fcb8d43d`
  (2026-11-20 16:14 UTC; jajohns, started in `~/Files`).
- **todooo (2026-11-20): what the `livestock/` collection leaves out, to take up if wanted.** Ingested 2026-11-20, all
  unpublished: `livestock/glw4` (GLW4 2020: six species, density and number, at 300 and 30 arcseconds), `livestock/gleam3`
  (GLEAM 3 animal products, 2015) and `livestock/gpw` (Global Pasture Watch FAOSTAT-adjusted headcounts of cattle, buffalo,
  goat, sheep and horse, 2020 only). Left out on purpose: (1) the other 22 years of the Pasture Watch headcounts (2000 to
  2022): add them to `YEARS` in `livestock/gpw/gpw_base_data_ingestion.py` and rerun, about a minute a raster; (2) the
  Pasture Watch densities with their 95 percent interval (Zenodo 17486471 cattle, 17485929 buffalo, 17490112 goat,
  17490692 sheep, 17490457 horse, v1), which are per km2 of land able to carry livestock, not of the cell, and so need
  the potential-land maps (Zenodo 14933679) as weights; (3) GLW4's aggregate layers (livestock units, ruminants: FAO's
  bucket does not state the coefficients); (4) GLEAM 3's emissions and emission intensities (downloaded, in
  `livestock/gleam3/raw/MAPSET/`; an intensity needs overviews weighted by production); (5) AGLW (Du et al. 2025,
  doi:10.5194/essd-17-5543-2025; data 10.5281/zenodo.17128483; annual 1961 to 2021 at 5 km, downscaled from FAOSTAT with
  GLW4 as a guide, so not independent of it) and the FAO/ILRI production systems map (about 2010). GLEAM 3 is
  CC-BY-NC-SA-4.0 and set aside for now (2026-11-20): its tier (internal, not public) is to be decided before it is
  published.
  Conversation: session `7e2be746-7f43-4de2-a2b3-d4a91cf7c458`, message `fbb94a02-9d75-45cc-a38a-1bc045f9e547`
  (2026-11-20 16:35 UTC; jajohns, started in `~/Files`); the research behind it is at message
  `62d59a7a-ab32-4ff1-aa2b-6571837028ec` (2026-11-19 10:53 UTC).
- **todoo (2026-11-19): what is left of CROPGRIDS crop type.** Published 2026-11-20 (release 2026.11.20.2, the `crops`
  collection): `crops/cropgrids/cropgrids_dominant_crop_2020.tif` and `cropgrids_crop_mix_2020.tif`, categorical POGs
  on the 180-arcsecond rung with `cropgrids_crop_class_base_data_legend.csv` (248 classes; colours ours, set in
  `CROP_GROUPS` and `CROP_COLORS` of `crops/cropgrids/cropgrids_base_data_ingestion.py`). The 346 per-crop POGs
  (`harvested_area/`, `crop_area/`) are listed as `unpublished`, by the user's choice. Remaining: (1) add the two class
  maps to `base_qgis_project.qgz`. (2) Remove `crops/cropgrids/intermediate/` (3 GB: the unpacked NetCDFs and each POG's
  intermediates) once the POGs are checked. (3) Decide whether the per-crop POGs go public (0.8 GB). Not ingested:
  `qual` and `set` of each crop.
  Alternatives considered, from memory: SPAM 2020 (46 crops, 5 arcmin, with yield and production by irrigated/rainfed;
  `crops/spam/ingest_spam_2020.py` exists), ESA WorldCereal (10 m, few classes), GEOGLAM crop masks, MIRCA-OS, and national
  field-level maps (USDA CDL, AAFC, JRC EU crop map, MapBiomas).
  Conversation: session `8f900956-64c9-46e8-9c00-f062c6741ae9`, message `9ad79a24-f81f-454d-88a7-9fc5e02557c5`
  (2026-11-19 08:04 UTC; jajohns, started in `~/Files`).
- **todo (2026-11-18): download and ingest the Spatial Database of Planted Trees v2.** Not downloaded: the Global Forest Watch
  data API (`https://data-api.globalforestwatch.org/dataset/gfw_planted_forests/v20231128`) refuses downloads without an API
  key, which needs a Global Forest Watch account, and the WRI page links only the report. With a key, the 10 m `simpleType`
  and `simpleName` rasters or the GeoPackage go in `forests/sdpt/raw/`; then an ingestion script in the style of
  `forests/tmf/`.
  Conversation: session `fa029cce-b7d8-4921-917c-36f14eaa4d1a`, message `1bcb8331-361c-4aa8-973b-ad3729d8312e`
  (2026-11-18 12:20 UTC; jajohns, started in `~/Files`).

## hazelbean

- **todoo (2026-11-20): have publishing offer to retire what should no longer be served.** `hb.retire_base_data` (run
  from `earth_economy_devstack/retire_base_data.py`) withdraws a published dataset when it is named by hand.
  `publish_base_data_from_manifests` reports what needs it and does nothing: `not_in_manifest` for a published file no
  manifest lists, `tier_changed` for a row published on one tier and listed on another (it keeps being served where it
  was). Wanted: the dry run's report ending with the ref paths to retire, ready to paste into `retire_base_data.py`,
  and a single step that retires and republishes a row on its new tier.
  Conversation: session `7c871613-9050-46ba-9156-1affedf9b635`, message `ac1af0b8-3623-405b-8853-525543fc972e`
  (2026-11-20 18:26 UTC; jajohns, started in `~/Files`).

- **todo (2026-11-19): internal tier of the base data store, with two ways in.** Paying clients get the files that are
  `tier=internal` in the manifests (no row has that tier yet: see step 0). Decided: one
  internal bucket, `teems-private-data`, reached two ways that do not affect each other: (a) a per-client read-only R2
  token on the S3 endpoint, for scripts, GDAL and QGIS (`/vsis3/teems-private-data/<ref path>`); (b) Cloudflare Access
  (login by email code) in front of a custom domain, `internal.teemlabs.org`, for people who only want to click and
  download. This is step G of `docs/proposal_base_data_store.qmd` ("Tiers and access"), which was updated on
  2026-11-20 to this design (it had proposed tokens and later a Worker with byte quotas; the Worker stays an option only
  if quotas are wanted). **Done 2026-11-20 (steps 2 and the once-only part of 6):** the bucket
  exists with its `r2.dev` URL off; the Access application guards `internal.teemlabs.org` (team domain
  `internal-teemlabs-data.cloudflareaccess.com`, policy "Initial" allowing only the curator, email-code login), checked
  from outside: a request without a login is redirected; a read-only Account API token scoped to the bucket
  (`test-justin-2026-11` or similar, the curator's test token) read `test-image.png` through `/vsis3/`. The bucket holds
  only that test image. The remaining Cloudflare steps were checked against Cloudflare's docs that day, not run; the
  token form's expiry field and IP filtering are not in the R2 token docs. Ownership is split: the code is hazelbean's, the dashboard work is
  the curator's (Justin; Claude does not create tokens or change account settings), the pages are the devstack's.
  0. *Sort the unpublished rows.* The manifest's `tier` is `public`, `internal` or `unpublished` since 2026-11-20 (`TIERS` in
     `hazelbean/base_data_processing.py`), and every row that said private, 482 in 14 manifests, now says
     `unpublished`: listed, hosted nowhere. Only the 23 GLC_FCS30D years are there for their size (590 GB). The rest
     were being held back and are small (CROPGRIDS, HydroSHEDS, GLW4, GMW, IFL, TMF, GSW, GDW, mining, greenhouses,
     TNC human modification, global forest management: 25 GB together, CC-BY or similar) or have a licence question
     (`livestock/gleam3`, CC-BY-NC-SA). Give each `public`, `internal` or leave it, by editing its manifest's `tier`
     column and the override in its ingestion script where there is one. Decide too whether an unpublished dataset is
     named on the public pages as existing and available on request.
  1. *Decide first.* Does every client get the whole internal tier? A token reads the whole bucket and cannot be limited
     to a folder, while Access can be limited by path. If clients buy different datasets, either a bucket per product
     or those clients get the browser door only. Also write the licence terms (no redistribution, term, citation): a
     downloaded file cannot be taken back, and a token or a shared mailbox can be passed on, so the terms are the real
     control.
  2. *Bucket (dashboard).* Create `teems-private-data` in the same account, no custom domain, `r2.dev` URL left off.
     Give the curator's write token access to it (or make a second one) and note which in `machine.env`.
  3. *Publishing (hazelbean): done 2026-11-20.* A row's tier picks the bucket for its files (`BUCKETS`, `URLS` in
     `hazelbean/base_data_processing.py`); the release, catalogue entries, sidecars and pages stay in the public bucket,
     so the public pages list an internal file with its description, marked "requires credentials" and linked to
     `internal.teemlabs.org`. First use: `forests/gmw` (a trial; CC-BY, could be public). Not built: the gate rule
     refusing an internal publication without a redistribution right in `license`.
  4. *Script door, per client (dashboard).* R2 API tokens: one per client, never shared between clients, Object Read
     only, scoped to `teems-private-data`, named `client-<name>-<yyyy-mm>`, expiring with the contract. The page shows
     the Access Key ID and Secret Access Key once. Paste them into a one-time secret link (Bitwarden Send, 1Password
     share, onetimesecret.com; one view, short expiry), not into email or a saved file, as five lines:
     `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_S3_ENDPOINT=<account id>.r2.cloudflarestorage.com` (no
     `https://`), `AWS_REGION=auto`, `AWS_VIRTUAL_HOSTING=FALSE`, plus the bucket name and a small test ref path.
     Whether a token can also be limited to the client's IP addresses is unconfirmed for R2's S3 keys; check.
  5. *Client instructions (devstack docs).* A page in `docs/base_data/` to send with the link: on Mac or Linux the five
     lines go, each with `export`, in `~/.teems_private.env` (`chmod 600`), sourced from `~/.zshrc` or `~/.bashrc`; on
     Windows one `setx` per line and a new terminal; test with `gdalinfo /vsis3/teems-private-data/<test ref path>`.
     Two warnings: the names are the standard AWS ones, so a client who also uses Amazon S3 sources the file by hand
     only where needed; a 403 is usually a stray space or quote in a pasted value. Until `p.get_path` resolves from R2
     (step D), clients use GDAL, QGIS, rasterio, `rclone`, `aws s3 cp --endpoint-url` or boto3.
  6. *Browser door, once (dashboard); can wait for the first browser-only client.* Turn on Zero Trust (team name, free
     plan, recalled as 50 users). Keep the default one-time PIN login. Create the self-hosted Access application for
     `internal.teemlabs.org` with an Allow policy naming only the curator, **before** attaching that domain to the
     bucket: attached first, the bucket is public until the policy exists. Then attach the domain and test in a
     private window, with an address that is and one that is not on the list. Per client: an Access group
     `client-<name>` of named work emails (a whole domain is possible but loses the tie to individuals), added to the
     policy; the instructions are a URL and "enter your email, type the code", and need no secret link.
  7. *What the pages still lack (hazelbean, devstack).* (a) The unpublished rows, listed like the internal ones with
     "available on request" (decided 2026-11-20: all files are listed eventually); they are in no release, so
     `write_base_data_index_pages` must take them from the manifests, and their size from the local file. (b) A line on
     each page with an internal file saying how to get credentials, pointing at the client instructions of step 5.
     (c) `p.get_path` reading an internal file with the caller's credentials, through `internal.teemlabs.org` rather
     than the bucket where it can. (d) Later, a download allowance for a free tier ("up to a size", by bounding-box
     reads): neither door meters, so it needs a Cloudflare Worker on `internal.teemlabs.org` that identifies the caller
     and counts bytes; an allowance belongs to an account, not a manifest row. See "Tiers and access" in the proposal.
  8. *Client log.* A private list, outside any repository: client, licensed datasets, token name, Access group, issue
     and expiry dates. Cloudflare records nothing about a token but its name, and neither door gives a report of what
     was downloaded (Access logs logins only).
  9. *Offboarding.* Both doors: delete the client's token; remove their Access group from the policy and revoke their
     active sessions (removing an email alone leaves them logged in until the session ends). A leaked secret: roll that
     client's token and send a new link.
  Not planned: scripted access through Access (`cloudflared` login and a per-session header over `/vsicurl/`), untested
  with POG window reads and unnecessary while tokens exist; Access service tokens, which are shared secrets again.
  Order: 1, 4 and 5 make the tier usable by a script-using client; 6 and 7 follow when a browser-only client appears.
  Conversation: session `7c871613-9050-46ba-9156-1affedf9b635`, message `560959af-7047-4aa1-877d-b2ba493da0fe`
  (2026-11-19 08:45 UTC; jajohns, started in `~/Files`).
- **todo (2026-11-19): make a published tile set usable by someone who downloads only its VRT.** A tile set's VRT lists its tiles by
  paths relative to itself, so a VRT downloaded from the store without its tiles opens in QGIS as a blank layer (GDAL opens
  it, then every read fails with "no such file"; tested on a copy of `forests/gmw/gmw_2020.vrt`). Opened by URL instead (QGIS:
  Add Raster Layer, Protocol HTTP(S)), the relative paths resolve against the URL and only the tiles a view needs are
  fetched. Two parts. (1) Say so where the file is offered: beside the tile-set pill on the dataset page
  (`_get_dataset_table_html` in `hazelbean/base_data_processing.py`), give the URL-opening instruction and the VRT's
  address to copy, rather than a plain download link. (2) Only if people still trip on it: publish a second index beside
  each tile set whose sources are absolute `/vsicurl/https://data.teemlabs.org/...` addresses, which works after download
  but always reads from the store even when the tiles are local; decide its name and whether it is a manifest row. Check
  both against the bucket once a tile set is published: a zoomed-in view should be quick, a whole-globe view has to open
  every tile for its overview (1,696 for a mangrove year) and may need a coarse companion POG instead. Related: the
  `p.get_path(ref_path, bb=...)` item below, the route for devstack users.
  Conversation: session `fa029cce-b7d8-4921-917c-36f14eaa4d1a`, message `2db1cfe9-57fa-4e7d-9d42-dbcd96a4250c`
  (2026-11-19 07:58 UTC; jajohns, started in `~/Files`).
- **todo (2026-11-18): `hb.make_path_pog` fails on a covariate raster with no valid cell.** GDAL's `ComputeStatistics` returns
  nothing for a band that is all nodata, and `_write_cog_with_pyramid_overviews` then fails with "Value after * must be an
  iterable, not NoneType" (`hazelbean/pog.py`, where `stats_by_band` is unpacked into `_set_band_statistics`). Met on the 147
  open-ocean tiles of JRC Global Surface Water, which `water/gsw/gsw_base_data_ingestion.py` now skips. Decide what an
  all-nodata covariate POG or tile is (refused with a clear message, or written with no statistics and accepted by
  `hb.is_path_pog`), and add a test.
  Conversation: session `fa029cce-b7d8-4921-917c-36f14eaa4d1a`, message `1bcb8331-361c-4aa8-973b-ad3729d8312e`
  (2026-11-18 12:20 UTC; jajohns, started in `~/Files`).
- **todo (2026-11-17): resumable intermediates.** A half-finished run should pick up at the first file that is missing,
  at every step and not only at finished products. Today `hb.make_path_pog` names its intermediates through `hb.temp`
  with a random stamp, writes them in place, and (outside base data processing, where they are now kept) deletes them on
  success, so a rerun can neither find nor trust them. Four parts: (1) deterministic names, `<output stem>_<step>.tif`
  in the `intermediate_dir` it is given; (2) atomic writes, each step to `<name>_building.tif` and renamed when done, so
  a file that exists is complete; (3) one step helper in hazelbean that returns an output that exists and otherwise runs
  the step, with `make_path_pog`, `make_paths_pog_tiles`, `write_pog_from_pog_tileset` and the ingestion tasks moved
  onto it; (4) an explicit cleanup function that deletes the intermediates of products that exist, since a dense
  1-arcsecond tile's intermediates are about twice its size. Decide with it whether a step is redone when its output is
  older than its input (make-style); existence alone reuses a stale file. Then replace the "kept by default, not reused"
  sentences in `docs/_conventions_reference.md` (ProjectFlow conventions, intermediates) with the rule. Start in
  `hazelbean/pog.py` (`make_path_pog`'s `intermediate()` helper).
  Conversation: session `fa029cce-b7d8-4921-917c-36f14eaa4d1a`, message `73a3430f-6402-41e8-a715-20fba64fbc87`
  (2026-11-17 14:57 UTC; jajohns, started in `~/Files`).
- **todo (2026-11-17): `p.get_path(ref_path, bb=...)` for tile sets.** Given the ref path of a tile set's VRT
  (`<stem>.vrt` or `<stem>_partial.vrt`) and a bounding box, resolve only the tiles the box touches: use the ones already
  in the local `base_data`, download the missing ones from the store to their places under `subpogs/`, and return a local
  VRT over them (or the local VRT, when every tile it lists is present). Today `get_path` takes a ref path only, has no
  bounding-box argument, and treats a `.vrt` as an ordinary file, so it would fetch the VRT without its tiles. Everything
  it needs exists: the VRT lists each tile and its box (`hb.parse_tile_filename`, `hb.get_tile_bb_from_corner_string`),
  `hb.list_tile_bbs_for_bb` gives the tiles a box overlaps, the store serves each tile at the same relative path as on
  disk, and `hb.build_pog_tileset_vrt` indexes whatever is local. A box that reaches a tile a partial set has not
  produced should say so rather than silently read zero. Start in `hazelbean/project_flow.py` (`ProjectFlow.get_path`);
  the design is the `subset=` argument of `docs/proposal_base_data_store.qmd` (phase E) and "Tile sets in base data" in
  `docs/pogs.qmd`.
  Conversation: session `fa029cce-b7d8-4921-917c-36f14eaa4d1a`, message `99529f0a-bd8d-4ec1-ba9a-d877bfca545f`
  (2026-11-17 14:41 UTC; jajohns, started in `~/Files`).

## general (no repo)

- **todo (2026-11-19): a searchable archive of all my Claude chats, across all computers.** Today the conversations are
  in separate places and none can be searched together: Claude Code sessions are JSONL transcripts on the machine that
  ran them (`~/.claude/projects/<project folder>/<session id>.jsonl`, one folder per starting directory, kept through
  compaction); cloud sessions and the chat-tab conversations are on Anthropic's side, the chats also on web and phone.
  Wanted: one archive holding all of them, searchable by text, with each hit traceable to its machine, session and
  date. To decide: where it lives (a private repo or a synced folder, never a public one, since transcripts hold
  paths, data and pasted secrets); how each machine's transcripts get there (a scheduled copy per machine into
  `<archive>/<machine>/`, append-only, rather than syncing `~/.claude/projects` itself, whose folders are named for
  absolute paths and whose live files would conflict); how the chat-tab conversations are added (claude.ai's data
  export, recalled as Settings, Privacy, Export data, not checked); and the search itself (plain `rg` over the JSONL
  to begin with, a SQLite full-text index or rendered Markdown per session if that proves too raw). Start by listing
  the computers and counting what each holds. The `Conversation:` lines in this file point into those transcripts, so
  the archive would also make them usable from any machine.
  Conversation: session `c5f91e3d-36de-4fc9-9fd7-39c66996f054`, message `2bf0f080-c786-4212-a829-c74854a4c921`
  (2026-11-19 18:06 UTC; jajohns, started in `~/Files`).
- **todo (2026-12-01): put the `valuetool_categorical` QGIS plugin on GitHub and offer its feature upstream.** The plugin
  (`~/Files/software/valuetool_categorical`, a fork of Value Tool that shows the category names of raster values) is
  served to the lab from `docs/misc_tools/` as a QGIS plugin repository, but its source is only a local clone whose
  `origin` is still the upstream repository. To do: create the fork on GitHub and push the `valuetool_categorical`
  branch (the GPL expects the source to be available to those who get the zip); fill in `tracker` and `repository` in
  `valuetool_categorical/metadata.txt` and release again (the steps are in the plugin's README); open a pull request
  to <https://github.com/jorgealmerio/valuetool> from the `category-names` branch, which holds the feature alone on
  upstream 3.1.1 without the rename; and try the plugin on QGIS 3, which its metadata claims but only 4.2.3 was
  tested. A listing in the official QGIS plugin repository waits on the answer to the pull request.
  Conversation: session `3776ccdb-f50e-484a-bdad-3f4d51791238`, message `ab617a7a-2bfa-4538-921f-ae823dc2eddc`
  (2026-11-30 16:29 UTC; jajohns, started in `~/Files`).
