"""Publish base data: combine every dataset manifest (*_base_data_manifest.csv) under the local base_data and publish what
is new or changed as one release.

Each dataset folder carries its own manifest, written by the ingestion script beside it (<name>_base_data_ingestion.py).
A listed raster that isn't a POG yet is converted first, using its row's variable_class.

Leave DRY_RUN = True first: it reports every row (new, changed, unchanged, needs_pog, unfinished, missing locally,
unsupported, not in a manifest) and runs the gate on what would be published, writing nothing. To publish, set
DRY_RUN = False and describe the change in NOTE. Rerunning after publishing is safe: rows whose bytes are already
published are reported as unchanged and skipped. Every real run ends by rebuilding the pages of https://data.teemlabs.org
from the templates in docs/base_data (needs Quarto), then writes each published file's geometamaker yml sidecar
(linneabean.metadata: the manifest row, the catalogue entry and the file's header, as <ref path>.yml beside the file) and
uploads the sidecars whose text changed; a dry run builds them into a temporary folder and reports. Last, a real run
renders every dataset folder's readme.md as readme.html beside it, in the look of the site (hb.write_base_data_readme_html):
a local page, for published and unpublished folders alike, that is not uploaded.
"""
import os

import hazelbean as hb
from linneabean import metadata

DRY_RUN = "2026-11-19"  # a date in the past: a dry run. Set today's date to publish.
NOTE = "Add Global Mangrove Watch v4.1.12 on the internal tier (trial): four tile sets, the union vector and the country table."  # REQUIRED to publish: like a commit message.
BASE_DATA_DIR = None  # None: ~/Files/base_data
SITE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "base_data")  # the page templates
CONTACT = dict(organization="NatCap TEEMs, University of Minnesota", individual_name="Justin Andrew Johnson", email="jajohns@umn.edu")  # the sidecars' contact

hb.publish_base_data_from_manifests(base_data_dir=BASE_DATA_DIR, note=NOTE, dry_run=DRY_RUN, site_dir=SITE_DIR)
metadata.publish_base_data_sidecars(base_data_dir=BASE_DATA_DIR, contact=CONTACT, dry_run=DRY_RUN)
if not hb.resolve_dry_run(DRY_RUN):
    hb.write_base_data_readme_html(SITE_DIR, base_data_dir=BASE_DATA_DIR)
