#!/usr/bin/env python3
"""Run manual gold proposal regression tests with parallel document workers."""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any


DEFAULT_DOCS = ["000084k", "000215k", "000218k", "000262k", "000332k", "000505k", "000517k"]
DEFAULT_SRC = Path(r"D:\POSAO\OllamaProjects\LEGALFILES\test_data\manual\konflikti")
DEFAULT_ASSERTIONS = DEFAULT_SRC / "results"
DEFAULT_OUT = DEFAULT_SRC / "results_p0fix"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run manual gold regression in parallel.")
    parser.add_argument("--docs", nargs="*", default=DEFAULT_DOCS)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--src-root", type=Path, default=DEFAULT_SRC)
    parser.add_argument("--assertion-root", type=Path, default=DEFAULT_ASSERTIONS)
    parser.add_argument("--out-root", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--db", type=Path, default=Path("legal_assertions.db"))
    parser.add_argument("--gold", type=Path, default=Path("manual_gold_conflicts.json"))
    parser.add_argument("--out-json", type=Path, default=Path("manual_gold_eval.json"))
    parser.add_argument("--out-md", type=Path, default=Path("MANUAL_GOLD_EVAL.md"))
    parser.add_argument("--formal-gold", type=Path, default=Path("manual_formal_gold.json"))
    parser.add_argument("--formal-out-json", type=Path, default=Path("manual_formal_gold_eval.json"))
    parser.add_argument("--formal-out-md", type=Path, default=Path("MANUAL_FORMAL_GOLD_EVAL.md"))
    parser.add_argument("--skip-formal-eval", action="store_true")
    parser.add_argument("--top-k", type=int, default=25)
    parser.add_argument("--max-rule-rank", type=int, default=8)
    parser.add_argument("--retrieve-internal-pool", type=int, default=160)
    parser.add_argument("--char-similarity-limit", type=int, default=80)
    parser.add_argument(
        "--proposal-assertion-origin",
        choices=["auto", "trusted", "api", "local"],
        default="auto",
    )
    parser.add_argument("--api-generated-auto-final", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--pair-stack", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument("--pair-stack-mode", choices=["red", "candidate", "f1"], default="f1")
    parser.add_argument("--pair-stack-service-url", default="")
    parser.add_argument("--no-retrieval-cache", action="store_true")
    parser.add_argument("--timing-detail", choices=["none", "phase", "assertion"], default="phase")
    parser.add_argument("--show-worker-output", action="store_true")
    return parser.parse_args()


def run_doc(stem: str, args: argparse.Namespace) -> dict[str, Any]:
    started = time.perf_counter()
    cmd = [
        sys.executable,
        "run_single_proposal_test.py",
        "--proposal-txt",
        str(args.src_root / f"{stem}.txt"),
        "--proposal-json",
        str(args.assertion_root / f"{stem}.assertions.json"),
        "--db",
        str(args.db),
        "--out-dir",
        str(args.out_root),
        "--out-json",
        str(args.out_root / f"{stem}.conflict_report.json"),
        "--out-md",
        str(args.out_root / f"{stem}.conflict_report.md"),
        "--top-k",
        str(args.top_k),
        "--max-rule-rank",
        str(args.max_rule_rank),
        "--retrieve-internal-pool",
        str(args.retrieve_internal_pool),
        "--char-similarity-limit",
        str(args.char_similarity_limit),
        "--proposal-assertion-origin",
        args.proposal_assertion_origin,
        "--timing-detail",
        args.timing_detail,
    ]
    if args.api_generated_auto_final:
        cmd.append("--api-generated-auto-final")
    else:
        cmd.append("--no-api-generated-auto-final")
    if args.pair_stack:
        cmd.extend(["--pair-stack", "--pair-stack-mode", args.pair_stack_mode])
        if args.pair_stack_service_url:
            cmd.extend(["--pair-stack-service-url", args.pair_stack_service_url])
    if args.no_retrieval_cache:
        cmd.append("--no-retrieval-cache")
    proc = subprocess.run(cmd, text=True, capture_output=True)
    elapsed = round(time.perf_counter() - started, 2)
    return {
        "doc": stem,
        "elapsed_seconds": elapsed,
        "returncode": proc.returncode,
        "stdout": proc.stdout.strip(),
        "stderr": proc.stderr.strip(),
    }


def output_path(root: Path, path: Path) -> Path:
    return path if path.is_absolute() else root / path


def main() -> int:
    args = parse_args()
    args.out_root.mkdir(parents=True, exist_ok=True)
    workers = max(1, min(args.workers, len(args.docs)))
    started = time.perf_counter()
    failures = []
    print(f"Running {len(args.docs)} docs with {workers} workers", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(run_doc, stem, args): stem for stem in args.docs}
        for future in as_completed(futures):
            result = future.result()
            status = "OK" if result["returncode"] == 0 else "FAIL"
            print(f"{status} {result['doc']} {result['elapsed_seconds']}s", flush=True)
            if args.show_worker_output and result["stdout"]:
                print(result["stdout"], flush=True)
            if result["returncode"] != 0:
                failures.append(result)
                if result["stdout"]:
                    print(result["stdout"], file=sys.stderr)
                if result["stderr"]:
                    print(result["stderr"], file=sys.stderr)
    if failures:
        return 1

    eval_cmd = [
        sys.executable,
        "evaluate_manual_gold.py",
        "--gold",
        str(args.gold),
        "--report-root",
        str(args.out_root),
        "--out-json",
        str(output_path(args.out_root, args.out_json)),
        "--out-md",
        str(output_path(args.out_root, args.out_md)),
    ]
    eval_proc = subprocess.run(eval_cmd, text=True, capture_output=True)
    if eval_proc.stdout.strip():
        print(eval_proc.stdout.strip(), flush=True)
    if eval_proc.stderr.strip():
        print(eval_proc.stderr.strip(), file=sys.stderr)
    if eval_proc.returncode != 0:
        elapsed = round(time.perf_counter() - started, 2)
        print(f"Total elapsed: {elapsed}s", flush=True)
        return eval_proc.returncode

    if not args.skip_formal_eval and args.formal_gold.exists():
        formal_eval_cmd = [
            sys.executable,
            "evaluate_formal_review_gold.py",
            "--gold",
            str(args.formal_gold),
            "--report-root",
            str(args.out_root),
            "--out-json",
            str(output_path(args.out_root, args.formal_out_json)),
            "--out-md",
            str(output_path(args.out_root, args.formal_out_md)),
        ]
        formal_eval_proc = subprocess.run(formal_eval_cmd, text=True, capture_output=True)
        if formal_eval_proc.stdout.strip():
            print(formal_eval_proc.stdout.strip(), flush=True)
        if formal_eval_proc.stderr.strip():
            print(formal_eval_proc.stderr.strip(), file=sys.stderr)
        if formal_eval_proc.returncode != 0:
            elapsed = round(time.perf_counter() - started, 2)
            print(f"Total elapsed: {elapsed}s", flush=True)
            return formal_eval_proc.returncode
    elapsed = round(time.perf_counter() - started, 2)
    print(f"Total elapsed: {elapsed}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
