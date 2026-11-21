"""Retire base data: withdraw published datasets from https://data.teemlabs.org, as one release that no longer lists them.

For a dataset that was published and should no longer be: one renamed, superseded, or moved off the public tier. The
dry run of publish_base_data.py reports such a file as not in a manifest. Retiring writes a new release without the
datasets, then deletes their files, their yml sidecars and the pages of folders left with nothing published, and
rebuilds the site's pages (needs Quarto). Catalogue entries and, unless REMOVE_ARCHIVED, earlier versions under static/
are kept. Local files and manifests are not touched.

Leave DRY_RUN a past date first: it reports the release and every key that would be deleted, changing nothing. To
retire, set today's date and describe the change in NOTE. A deletion cannot be undone.
"""
import os

import hazelbean as hb

DRY_RUN = "2026-11-19"  # a date in the past: a dry run. Set today's date to retire.
NOTE = "Withdraw the 3-arcsecond build of the 2020 global forest management map, superseded by a 1-arcsecond rebuild kept unpublished."  # REQUIRED: like a commit message.
REF_PATHS = ["forests/global_forest_management/forests_global_forest_management_2020.tif"]  # the published datasets to withdraw
REMOVE_ARCHIVED = False  # True: also delete their earlier versions under static/
BASE_DATA_DIR = None  # None: ~/Files/base_data
SITE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "docs", "base_data")  # the page templates

hb.retire_base_data(REF_PATHS, NOTE, remove_archived=REMOVE_ARCHIVED, site_dir=SITE_DIR, base_data_dir=BASE_DATA_DIR, dry_run=DRY_RUN)
