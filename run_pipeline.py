#!/usr/bin/env python3
import argparse
import os
import sys
import importlib.util
from pathlib import Path


def load_step(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Failed to load module from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def derive_outputs(input_xlsx: Path, out_dir: Path):
    base = input_xlsx.stem
    step1_out = out_dir / f"{base}_with_GeneID.xlsx"
    step2_out = out_dir / f"{base}_selected_and_fasta.xlsx"
    step3_out = out_dir / f"{base}_with_ExonCount.xlsx"
    step4_out = out_dir / f"{base}.fasta"
    return step1_out, step2_out, step3_out, step4_out


def main():
    parser = argparse.ArgumentParser(
        description="Run GPCR pipeline steps 1→4 in sequence."
    )
    parser.add_argument(
        "--input-xlsx",
        required=True,
        help="Path to input Excel file (original accessions).",
    )
    parser.add_argument(
        "--out-dir",
        default=".",
        help="Output directory for generated files (default: current directory).",
    )
    parser.add_argument(
        "--ncbi-email",
        default=os.getenv("NCBI_EMAIL", ""),
        help="NCBI email (or set NCBI_EMAIL env var).",
    )
    parser.add_argument(
        "--ncbi-api-key",
        default=os.getenv("NCBI_API_KEY", ""),
        help="NCBI API key (or set NCBI_API_KEY env var).",
    )
    args = parser.parse_args()

    input_xlsx = Path(args.input_xlsx).expanduser().resolve()
    if not input_xlsx.exists():
        raise SystemExit(f"Input file not found: {input_xlsx}")

    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    step1_out, step2_out, step3_out, step4_out = derive_outputs(input_xlsx, out_dir)

    repo_dir = Path(__file__).resolve().parent
    step1_path = repo_dir / "1_GeneID_v0.3.py"
    step2_path = repo_dir / "2_ProteinCuratingSequence_v0.1.py"
    step3_path = repo_dir / "3_ExonCount_v0.3.py"
    step4_path = repo_dir / "4_GenerateFasta_v0.1.py"

    step1 = load_step(step1_path, "step1")
    step2 = load_step(step2_path, "step2")
    step3 = load_step(step3_path, "step3")
    step4 = load_step(step4_path, "step4")

    if not args.ncbi_email or "@" not in args.ncbi_email:
        raise SystemExit("NCBI email is required. Use --ncbi-email or set NCBI_EMAIL.")

    # Step 1
    step1.INPUT_XLSX = str(input_xlsx)
    step1.OUTPUT_XLSX = str(step1_out)
    step1.NCBI_EMAIL = args.ncbi_email
    step1.NCBI_API_KEY = args.ncbi_api_key

    # Step 2
    step2.INPUT_XLSX = str(step1_out)
    step2.OUTPUT_XLSX = str(step2_out)
    step2.NCBI_EMAIL = args.ncbi_email
    step2.NCBI_API_KEY = args.ncbi_api_key

    # Step 3
    step3.INPUT_XLSX = str(step2_out)
    step3.OUTPUT_XLSX = str(step3_out)
    step3.Entrez.email = args.ncbi_email
    step3.Entrez.api_key = args.ncbi_api_key

    # Step 4
    step4.INPUT_XLSX = str(step3_out)
    step4.OUTPUT_FASTA = str(step4_out)

    print("[RUN] Step 1: Accession → GeneID")
    step1.main()
    print("[RUN] Step 2: Isoform curation + FASTA")
    step2.main()
    print("[RUN] Step 3: Exon count + chromosome")
    step3.main()
    print("[RUN] Step 4: Final FASTA export")
    step4.main()

    print("\n[OK] Pipeline complete")
    print(f" - {step1_out}")
    print(f" - {step2_out}")
    print(f" - {step3_out}")
    print(f" - {step4_out}")


if __name__ == "__main__":
    main()
