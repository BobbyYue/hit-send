#!/usr/bin/env python3
"""Validate once and return the exact source-bound response, without saving messages."""
import argparse
from pathlib import Path

import checked_delivery as delivery
import simple_pass
from validate_response import input_binding, validate_delivery


def checked_response(response, source, review, *, request=None, simple=False):
    response, source, review = map(Path, (response, source, review))
    contexts = [Path(request)] if request is not None else []
    if simple and not contexts:
        raise delivery.DeliveryBlocked("Missing current request")

    def verify():
        response_bytes, source_bytes, review_bytes = (p.read_bytes() for p in (response, source, review))
        request_bytes = [p.read_bytes() for p in contexts]
        payload = simple_pass.load(response_bytes)
        original = source_bytes.decode("utf-8")
        check = simple_pass.load(review_bytes)
        hashes = {str(p.resolve()): delivery.digest(raw) for p, raw in
                  ((response, response_bytes), (source, source_bytes), (review, review_bytes))}
        hashes.update({str(p.resolve()): delivery.digest(raw) for p, raw in zip(contexts, request_bytes)})
        binding = input_binding(response_bytes, source_bytes, *request_bytes)
        if simple:
            ok = simple_pass.validate(payload, original, simple_pass.load(request_bytes[0]), check, binding)
        else:
            ok = not validate_delivery(payload, original, check, binding)
        if not ok:
            raise delivery.DeliveryBlocked("Source-bound response check failed")
        return {"status": "pass", "review_method": "self-check",
                "artifact_sha256": delivery.digest(response_bytes), "verified_inputs": hashes}

    scripts = Path(__file__).resolve().parent
    return delivery.pack(response, [source, review, *contexts, *scripts.glob("*.py")], verify,
                         opaque_paths=[source, *contexts, *([review] if simple else [])])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("response", type=Path)
    parser.add_argument("--source", required=True, type=Path)
    kind = parser.add_mutually_exclusive_group(required=True)
    kind.add_argument("--review", type=Path)
    kind.add_argument("--simple-review", type=Path)
    parser.add_argument("--request", type=Path)
    parser.add_argument("--output", type=Path, help="Exclusive private envelope file; omit to return to the caller")
    args = parser.parse_args(argv)
    try:
        envelope = checked_response(args.response, args.source, args.review or args.simple_review,
                                    request=args.request, simple=args.simple_review is not None)
        delivery.emit(envelope, args.output)
        return 0
    except (OSError, ValueError, KeyError, TypeError):
        return delivery.blocked()


if __name__ == "__main__":
    raise SystemExit(main())
