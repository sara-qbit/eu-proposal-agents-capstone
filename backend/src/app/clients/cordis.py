"""CORDIS open data (ticket 19): who took part in each Horizon Europe and H2020 project, with
their SME flag and EU contribution. OpenAlex awards carry only a project's total, so the typical
SME contribution needs these files. They are bulk downloads (about 95 MB, updated monthly by the
Commission), read once by `python -m app.import_cordis` into PostgreSQL. Only the figures are
kept: no organisation names, addresses or contact forms."""

import csv
import io
import zipfile
from collections.abc import Iterator
from pathlib import Path

import httpx
from pydantic import BaseModel

from app.errors import ExternalAPIError

# The official "CORDIS - EU research projects" datasets (data.europa.eu), CSV edition.
CORDIS_FILES = (
    "https://cordis.europa.eu/data/cordis-HORIZONprojects-csv.zip",
    "https://cordis.europa.eu/data/cordis-h2020projects-csv.zip",
)
PARTICIPANTS_FILE = "organization.csv"
DOWN = "CORDIS open data could not be downloaded. Please try again later."


class Participant(BaseModel):
    project_id: str
    organisation_id: str
    sme: bool
    role: str  # coordinator, participant, thirdParty, associatedPartner, ...
    ec_contribution: float  # EUR; 0 when the file gives none (associated partners)


def _amount(text: str) -> float:
    try:
        return float(text) if text.strip() else 0.0
    except ValueError:
        return 0.0


def _rows(text: io.TextIOBase) -> Iterator[Participant]:
    for row in csv.DictReader(text, delimiter=";"):
        if not row.get("projectID"):
            continue
        yield Participant(
            project_id=row["projectID"].strip(),
            organisation_id=(row.get("organisationID") or "").strip(),
            sme=(row.get("SME") or "").strip().lower() == "true",
            role=(row.get("role") or "").strip(),
            ec_contribution=_amount(row.get("ecContribution") or ""),
        )


def read_participants(source: Path) -> Iterator[Participant]:
    """The participants in a CORDIS download (the zip) or in its organization.csv."""
    if source.suffix.lower() == ".zip":
        with zipfile.ZipFile(source) as zf, zf.open(PARTICIPANTS_FILE) as raw:
            yield from _rows(io.TextIOWrapper(raw, "utf-8-sig", newline=""))
    else:
        with source.open(encoding="utf-8-sig", newline="") as text:
            yield from _rows(text)


async def download(folder: Path, http: httpx.AsyncClient | None = None) -> list[Path]:
    """Download the CORDIS files into `folder` (streamed to disk)."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    async with http or httpx.AsyncClient(timeout=httpx.Timeout(30, read=300)) as client:
        for url in CORDIS_FILES:
            path = folder / url.rsplit("/", 1)[-1]
            try:
                async with client.stream("GET", url, follow_redirects=True) as resp:
                    resp.raise_for_status()
                    with path.open("wb") as out:
                        async for chunk in resp.aiter_bytes():
                            out.write(chunk)
            except httpx.HTTPError as exc:
                raise ExternalAPIError("cordis", DOWN, detail=f"{url}: {exc}") from exc
            paths.append(path)
    return paths
