"""Ticket 19: EU Funding for Startups, knowledge. The typical EU contribution an SME partner
received in the CORDIS Projects that match the Startup Profile, computed from the CORDIS open data
(one row per project participant: SME flag and EU contribution). The recorded rows in
`fixtures/cordis_organization.csv` are the real participants of the recorded matching projects."""

import zipfile
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
import respx

from app import import_cordis
from app.clients import cordis
from app.db import cordis as cordis_db
from app.errors import ExternalAPIError
from tests.conftest import FIXTURES
from tests.test_startup_matches import client, find, llm, services  # noqa: F401 (fixtures)

RECORDED_CSV = FIXTURES / "cordis_organization.csv"


@pytest_asyncio.fixture
async def startup(client, llm, services):  # noqa: F811
    """A signed-in client with the recorded Portal, OpenAlex and LLM answers."""
    return client


def zipped(tmp_path: Path) -> Path:
    """The recorded rows in the shape of the CORDIS download (organization.csv in a zip)."""
    path = tmp_path / "cordis-HORIZONprojects-csv.zip"
    with zipfile.ZipFile(path, "w") as zf:
        zf.write(RECORDED_CSV, "organization.csv")
        zf.writestr("project.csv", "not read")
    return path


def test_participants_are_read_from_the_cordis_download(tmp_path):
    rows = list(cordis.read_participants(zipped(tmp_path)))

    assert len(rows) == 94
    first = next(r for r in rows if r.organisation_id == "907860540")  # an SME partner
    assert (first.project_id, first.sme, first.role, first.ec_contribution) == (
        "101070546", True, "participant", 400000.0
    )  # fmt: skip
    associated = next(r for r in rows if r.role == "associatedPartner")
    assert associated.ec_contribution == 0.0 and not associated.sme  # an empty amount is 0
    assert not hasattr(first, "name")  # only the figures are kept, no names or addresses


async def test_the_import_replaces_earlier_rows(clean_db, tmp_path):
    source = zipped(tmp_path)

    assert await cordis_db.import_participants([source]) == 94
    assert await cordis_db.import_participants([source]) == 94  # again: replaced, not added
    assert await cordis_db.participant_count() == 94


async def test_the_first_start_import_skips_a_server_that_has_the_data(clean_db, tmp_path):
    """Ticket 25 (C63): Docker Compose imports once at first start (`--if-empty`); a restart
    keeps the rows it has, and a manual run without the flag still replaces them."""
    source = zipped(tmp_path)

    assert await import_cordis.import_once([source], if_empty=True) == 94  # empty: imported
    assert await import_cordis.import_once([source], if_empty=True) is None  # has rows: skipped
    assert await import_cordis.import_once([source], if_empty=False) == 94  # refresh: replaced
    assert await cordis_db.participant_count() == 94


def test_the_import_command_reads_the_if_empty_flag():
    assert import_cordis.parse_args(["--if-empty", "a.zip"]) == ([Path("a.zip")], True)
    assert import_cordis.parse_args([]) == (None, False)


async def test_the_import_downloads_the_official_files_when_none_are_given(clean_db, tmp_path):
    body = zipped(tmp_path).read_bytes()
    with respx.mock() as mock:
        routes = [mock.get(url).mock(return_value=httpx.Response(200, content=body))
                  for url in cordis.CORDIS_FILES]  # fmt: skip

        count = await cordis_db.import_participants(download_to=tmp_path / "download")

    assert all(r.call_count == 1 for r in routes)
    assert count == 94 * len(cordis.CORDIS_FILES)


async def test_a_failed_download_is_an_external_api_error(tmp_path):
    with respx.mock(assert_all_called=False) as mock:  # the first failure stops the download
        for url in cordis.CORDIS_FILES:
            mock.get(url).mock(return_value=httpx.Response(503))
        with pytest.raises(ExternalAPIError) as raised:
            await cordis.download(tmp_path)

    assert raised.value.user_message == cordis.DOWN and raised.value.source == "cordis"


async def test_typical_sme_contribution_from_recorded_cordis_data(startup, tmp_path):
    await cordis_db.import_participants([zipped(tmp_path)])

    r = await find(startup)

    assert r.status_code == 200, r.text
    sme = r.json()["sme_contribution"]
    # 17 SME participations with an EU contribution in 8 matching consortium projects:
    # the median and the middle half of what each received
    assert sme["median"] == 352450.0
    assert (sme["low"], sme["high"]) == (240000.0, 500000.0)
    assert sme["participations"] == 17
    assert sme["projects"] == 8 and sme["searched"] == 8
    assert sme["note"] == ""


async def test_single_beneficiary_grants_are_not_counted(startup, tmp_path):
    """The EIC Accelerator project 101297193 is one SME alone (EUR 2.5M): not a consortium."""
    await cordis_db.import_participants([zipped(tmp_path)])

    sme = (await find(startup)).json()["sme_contribution"]

    assert sme["participations"] == 17 and sme["median"] < 2499306.25


async def test_without_the_cordis_data_the_figure_says_why(startup):
    sme = (await find(startup)).json()["sme_contribution"]

    assert sme["median"] is None and sme["participations"] == 0
    assert sme["note"] == (
        "The CORDIS participant data is not loaded on this server yet, so the typical SME "
        "contribution cannot be shown."
    )


async def test_when_no_matching_project_has_an_sme_partner_the_figure_says_so(startup, tmp_path):
    source = tmp_path / "organization.csv"
    source.write_text(
        '"projectID";"organisationID";"SME";"role";"ecContribution"\n'
        '"820394";"1";"false";"coordinator";"900000"\n',
        encoding="utf-8",
    )
    await cordis_db.import_participants([source])

    sme = (await find(startup)).json()["sme_contribution"]

    assert sme["median"] is None and sme["searched"] == 8
    assert sme["note"] == (
        "None of the 8 matching CORDIS Projects lists an SME partner with an EU contribution."
    )
