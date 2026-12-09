"""Command-line interface for quick footwear sizing predictions."""

from __future__ import annotations

import argparse
import json
import sys

from fitlogic.engine import FootProfile, SizingEngine


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="FitLogic CLI — European footwear sizing calculator.")
    parser.add_argument("--brand", default="nike", help="Reference brand (default: nike).")
    parser.add_argument("--size", type=float, required=True, help="Reference size (e.g. 42 or 42.5).")
    parser.add_argument("--system", default="EU", choices=("EU", "CM", "US_M", "US_W", "UK"))
    parser.add_argument("--width", default="normal", choices=("normal", "ancho", "muy_ancho"))
    parser.add_argument("--insole", action="store_true", help="Include custom orthopedic insole offset.")
    parser.add_argument("--sock", default="normal", choices=("fino", "normal", "grueso"))
    parser.add_argument("--pref", default="estandar", choices=("ajustado", "estandar", "holgado"))
    parser.add_argument("--model", default="wallaby", help="Target catalog model ID (default: wallaby).")
    parser.add_argument("--rank-all", action="store_true", help="Rank all catalog models for this profile.")
    parser.add_argument("--json", action="store_true", dest="as_json", help="Print raw JSON output.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    engine = SizingEngine()
    profile = FootProfile(
        reference_brand=args.brand,
        reference_size=args.size,
        size_system=args.system,
        foot_width=args.width,
        uses_insole=args.insole,
        sock_thickness=args.sock,
        fit_preference=args.pref,
    )

    if args.rank_all:
        ranked = engine.recommend_best_models(profile)
        if args.as_json:
            print(json.dumps(ranked, indent=2, ensure_ascii=False))
        else:
            for idx, item in enumerate(ranked, start=1):
                print(
                    f"{idx}. {item['model_name']} ({item['model_id']}) -> "
                    f"EU {item['recommended_size_eu']} | Score: {item['fit_score']}/100 ({item['fit_confidence']})"
                )
        return 0

    try:
        res = engine.predict(profile, args.model)
    except KeyError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.as_json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        pred = res["prediction"]
        print(f"Model: {pred['model_name']} | Recommended EU Size: {pred['recommended_size_eu']} ({pred['fit_confidence']})")
        for step in pred["reasoning"]:
            print(f"  - {step}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
