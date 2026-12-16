"""Signal Lab data: SEC insider-transaction data sets -> one compact table of Form 4 purchases and sales.

Pre-registration §2 and amendment A1. The SEC requires a contact in the User-Agent; it is read from the
untracked file signal_lab/.contact (or SEC_CONTACT) and never committed.

Run:  python -m signal_lab.data download     (quarterly ZIPs, cached in signal_lab/data/raw/)
      python -m signal_lab.data build        (-> signal_lab/data/insider_trades.csv.gz)
"""
from __future__ import annotations

import hashlib
import io
import os
import sys
import time
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "insider_trades.csv.gz"
MANIFEST = ROOT / "data" / "MANIFEST.csv"
BASE = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/"
FIRST = (2006, 1)


def _ua() -> str:
    contact = os.environ.get("SEC_CONTACT") or (ROOT / ".contact").read_text().strip()
    return f"ai-trading-lab research {contact}"


def quarters(today: date | None = None):
    today = today or date.today()
    y, q = FIRST
    while (y, q) <= (today.year, (today.month - 1) // 3 + 1):
        yield y, q
        y, q = (y + 1, 1) if q == 4 else (y, q + 1)


def _manifest_add(rows: list[dict]) -> None:
    df = pd.DataFrame(rows)
    if MANIFEST.exists():
        df = pd.concat([pd.read_csv(MANIFEST), df]).drop_duplicates("file", keep="last")
    df.to_csv(MANIFEST, index=False)


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    s = requests.Session()
    s.headers["User-Agent"] = _ua()
    rows = []
    for y, q in quarters():
        name = f"{y}q{q}_form345.zip"
        p = RAW / name
        if not p.exists():
            r = s.get(BASE + name, timeout=120)
            time.sleep(0.2)  # well under the SEC's 10 requests a second
            if r.status_code == 404:
                print(name, "not published yet")
                continue
            r.raise_for_status()
            p.write_bytes(r.content)
        rows.append({"file": name, "source": BASE + name, "bytes": p.stat().st_size,
                     "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "downloaded": str(date.today())})
        print(name, p.stat().st_size)
    _manifest_add(rows)


def _tsv(z: zipfile.ZipFile, name: str, cols: list[str]) -> pd.DataFrame:
    inner = next(n for n in z.namelist() if n.upper().endswith(name))
    with z.open(inner) as f:
        return pd.read_csv(io.TextIOWrapper(f, encoding="utf-8", errors="replace"), sep="\t", usecols=cols,
                           dtype=str, quoting=3, on_bad_lines="skip")


def build() -> pd.DataFrame:
    parts = []
    for p in sorted(RAW.glob("*_form345.zip")):
        with zipfile.ZipFile(p) as z:
            sub = _tsv(z, "SUBMISSION.TSV", ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK",
                                             "ISSUERTRADINGSYMBOL"])
            own = _tsv(z, "REPORTINGOWNER.TSV", ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP",
                                                 "RPTOWNER_TITLE"])
            tr = _tsv(z, "NONDERIV_TRANS.TSV", ["ACCESSION_NUMBER", "NONDERIV_TRANS_SK", "TRANS_DATE", "TRANS_CODE",
                                                "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD",
                                                "SHRS_OWND_FOLWNG_TRANS"])
        sub = sub[sub["DOCUMENT_TYPE"].str.strip() == "4"]                    # Form 4 only; 4/A excluded
        tr = tr[tr["TRANS_CODE"].isin(["P", "S"])]
        rel = own["RPTOWNER_RELATIONSHIP"].fillna("")
        own = own.assign(is_director=rel.str.contains("Director"), is_officer=rel.str.contains("Officer"))
        own = own[own.is_director | own.is_officer]                          # officers and directors only
        df = tr.merge(sub, on="ACCESSION_NUMBER").merge(own, on="ACCESSION_NUMBER")
        parts.append(df)
        print(p.name, len(df))
    df = pd.concat(parts, ignore_index=True)
    df["filing_date"] = pd.to_datetime(df.pop("FILING_DATE"), format="%d-%b-%Y", errors="coerce")
    df["trans_date"] = pd.to_datetime(df.pop("TRANS_DATE"), format="%d-%b-%Y", errors="coerce")
    for c in ("TRANS_SHARES", "TRANS_PRICEPERSHARE", "SHRS_OWND_FOLWNG_TRANS"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["cik"] = pd.to_numeric(df.pop("ISSUERCIK"), errors="coerce").astype("Int64")
    df["owner_cik"] = pd.to_numeric(df.pop("RPTOWNERCIK"), errors="coerce").astype("Int64")
    df = df.rename(columns={"ACCESSION_NUMBER": "accession", "NONDERIV_TRANS_SK": "trans_id", "TRANS_CODE": "code",
                            "TRANS_SHARES": "shares", "TRANS_PRICEPERSHARE": "price",
                            "TRANS_ACQUIRED_DISP_CD": "acq_disp", "SHRS_OWND_FOLWNG_TRANS": "shares_after",
                            "ISSUERTRADINGSYMBOL": "symbol_at_filing", "RPTOWNER_TITLE": "title",
                            "RPTOWNER_RELATIONSHIP": "relationship"})
    keep = ["accession", "trans_id", "filing_date", "trans_date", "cik", "symbol_at_filing", "owner_cik",
            "relationship", "title", "is_director", "is_officer", "code", "acq_disp", "shares", "price",
            "shares_after"]
    df = df[keep].dropna(subset=["filing_date", "cik"]).drop_duplicates(["accession", "trans_id", "owner_cik"])
    df.to_csv(OUT, index=False, compression="gzip")
    print(OUT, len(df))
    return df


if __name__ == "__main__":
    {"download": download, "build": build}[sys.argv[1]]()
