import gzip
import hashlib
import json
from pathlib import Path
from typing import TypedDict

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"


class DataQualityReport(TypedDict):
    coverage: pd.DataFrame
    gaps: pd.DataFrame
    unclassified: int


def verify_snapshot(restore=False, root=DATA):
    manifest = json.loads((root / "manifest.json").read_bytes())
    for name, meta in manifest["files"].items():
        source = root / "reference" / name
        raw = gzip.decompress(Path(str(source)+".gz").read_bytes()) if name.endswith(".csv") else source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
            raise ValueError(f"Sai SHA-256 của bản lưu {name}")
        if name.endswith(".csv"):
            target = root / "raw" / name
            if restore and not target.exists():
                target.parent.mkdir(exist_ok=True)
                target.write_bytes(raw)
            if not target.exists() or target.read_bytes() != raw:
                raise ValueError(f"{target} khác bản lưu. Sao lưu riêng rồi chạy lại --restore.")
    return manifest


def quality_report(bundle) -> DataQualityReport:
    df = bundle.clean_countries
    for col in ("renewables_share_elec", "fossil_share_elec"):
        if not df[col].dropna().between(0, 100).all():
            raise ValueError(f"{col} ngoài [0,100]")
    return dict(coverage=bundle.coverage, gaps=bundle.imputation_report,
                unclassified=df.loc[df.income_group.eq("Chưa phân loại"), "iso_code"].nunique())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--restore", action="store_true")
    print(verify_snapshot(parser.parse_args().restore))
