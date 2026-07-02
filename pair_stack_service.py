#!/usr/bin/env python3
"""Local HTTP service for the stacked pair scorer.

The UI pipeline runs conflict analysis in subprocesses. This service keeps the
BERT model loaded between those subprocess runs, so repeated UI analyses avoid
the model startup cost.
"""

from __future__ import annotations

import argparse
import json
import os
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from pair_model_runtime import (
    DEFAULT_PAIR_BERT_MODEL_DIR,
    DEFAULT_PAIR_MODEL,
    DEFAULT_PAIR_MODEL_METADATA,
    DEFAULT_PAIR_STACK_EVAL,
    PairStackScorer,
)


STARTED_AT = time.perf_counter()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve the local stacked pair scorer over HTTP.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8798)
    parser.add_argument("--pair-model-path", type=Path, default=DEFAULT_PAIR_MODEL)
    parser.add_argument("--pair-model-metadata", type=Path, default=DEFAULT_PAIR_MODEL_METADATA)
    parser.add_argument("--pair-stack-eval", type=Path, default=DEFAULT_PAIR_STACK_EVAL)
    parser.add_argument("--pair-bert-model-dir", type=Path, default=DEFAULT_PAIR_BERT_MODEL_DIR)
    parser.add_argument("--pair-stack-mode", choices=["red", "candidate", "f1"], default="f1")
    parser.add_argument("--pair-bert-max-length", type=int, default=384)
    return parser.parse_args()


def json_response(handler: BaseHTTPRequestHandler, payload: Any, status: int = 200) -> None:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


def read_json_body(handler: BaseHTTPRequestHandler) -> dict[str, Any]:
    length = int(handler.headers.get("Content-Length") or "0")
    if not length:
        return {}
    payload = json.loads(handler.rfile.read(length).decode("utf-8"))
    return payload if isinstance(payload, dict) else {}


class PairStackServer(ThreadingHTTPServer):
    scorer: PairStackScorer
    score_lock: threading.Lock
    request_count: int

    def __init__(self, server_address: tuple[str, int], handler_class: type[BaseHTTPRequestHandler], scorer: PairStackScorer) -> None:
        super().__init__(server_address, handler_class)
        self.scorer = scorer
        self.score_lock = threading.Lock()
        self.request_count = 0


class Handler(BaseHTTPRequestHandler):
    server: PairStackServer

    def log_message(self, format: str, *args: Any) -> None:
        return

    def health_payload(self) -> dict[str, Any]:
        scorer = self.server.scorer
        return {
            "enabled": True,
            "loaded": True,
            "model_name": scorer.model_name,
            "model_path": str(scorer.bert_model_dir),
            "metadata_path": str(scorer.stack_eval_path),
            "thresholds": scorer.thresholds,
            "feature_config": scorer.tfidf_scorer.feature_config,
            "stack_mode": scorer.selected_mode,
            "stack_strategy": scorer.strategy,
            "stack_weight_bert": scorer.weight_bert,
            "tfidf_model_name": scorer.tfidf_scorer.model_name,
            "tfidf_model_path": str(scorer.tfidf_scorer.model_path),
            "bert_model_dir": str(scorer.bert_model_dir),
            "device": str(scorer.device),
            "pid": os.getpid(),
            "uptime_seconds": round(time.perf_counter() - STARTED_AT, 3),
            "request_count": self.server.request_count,
        }

    def do_GET(self) -> None:
        if self.path.rstrip("/") == "/health":
            json_response(self, self.health_payload())
            return
        json_response(self, {"error": "not_found"}, status=HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/score":
            json_response(self, {"error": "not_found"}, status=HTTPStatus.NOT_FOUND)
            return
        try:
            payload = read_json_body(self)
            proposal = payload.get("proposal") if isinstance(payload.get("proposal"), dict) else {}
            existing = payload.get("existing") if isinstance(payload.get("existing"), dict) else {}
            rule_result = payload.get("rule_result") if isinstance(payload.get("rule_result"), dict) else {}
            with self.server.score_lock:
                result = self.server.scorer.score(proposal, existing, rule_result)
                self.server.request_count += 1
            result["loaded_via_service"] = True
            result["service_pid"] = os.getpid()
            result["service_request_count"] = self.server.request_count
            json_response(self, result)
        except Exception as exc:
            json_response(self, {"error": str(exc)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)


def main() -> int:
    args = parse_args()
    scorer = PairStackScorer.load(
        tfidf_model_path=args.pair_model_path,
        tfidf_metadata_path=args.pair_model_metadata,
        bert_model_dir=args.pair_bert_model_dir,
        stack_eval_path=args.pair_stack_eval,
        selected_mode=args.pair_stack_mode,
        max_length=args.pair_bert_max_length,
    )
    server = PairStackServer((args.host, args.port), Handler, scorer)
    print(
        f"Pair stack service listening on http://{args.host}:{args.port} "
        f"model={scorer.model_name} device={scorer.device}",
        flush=True,
    )
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
