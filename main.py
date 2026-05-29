"""
온톨로지 기반 AI 내시 알고리즘 — 통합 진입점.

실행 흐름:
  1. TBox 빌드  (ontology/schema.py)
  2. ABox 적재  (ontology/instances.py)
  3. 추론기 실행 (ontology/reasoner.py)  [--reason 플래그]
  4. 보수행렬 구성 (nash/payoff.py)
  5. 내시 균형 계산 (nash/solver.py)
  6. 결과 출력 및 .owl 저장
"""
import argparse
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("main")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="온톨로지 기반 AI 내시 알고리즘"
    )
    p.add_argument(
        "--agenda",
        type=Path,
        default=None,
        help="JSON 형식 갈등 의제 파일 경로 (기본: 내장 샘플 데이터)",
    )
    p.add_argument(
        "--reason",
        action="store_true",
        help="HermiT 추론기 실행 (Java 필요)",
    )
    p.add_argument(
        "--output",
        type=Path,
        default=Path("output/pmo_conflict.owl"),
        help="온톨로지 저장 경로",
    )
    p.add_argument(
        "--agenda-id",
        type=str,
        default="Agenda_NewCity",
        help="N인 게임 구성 시 사용할 의제 ID",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()

    # ── Step 1: TBox 빌드 ──────────────────────────
    logger.info("Step 1: TBox 스키마 빌드 중...")
    from ontology.schema import build_tbox
    onto = build_tbox()
    logger.info("  완료: 클래스 %d개, 속성 정의됨",
                len(list(onto.classes())))

    # ── Step 2: ABox 적재 ──────────────────────────
    logger.info("Step 2: ABox 인스턴스 적재 중...")
    from ontology.instances import populate_from_json, load_sample
    with onto:
        if args.agenda and args.agenda.exists():
            populate_from_json(onto, args.agenda)
            logger.info("  완료: JSON 파일에서 적재 — %s", args.agenda)
        else:
            load_sample(onto)
            logger.info("  완료: 내장 샘플 데이터 적재 (국토부-환경부 신도시 갈등)")

    # 인스턴스 현황 출력
    agencies   = list(onto.GovernmentAgency.instances())
    alternates = list(onto.PolicyAlternative.instances())
    logger.info("  부처: %d개, 대안: %d개", len(agencies), len(alternates))

    # ── Step 3: 추론기 (선택) ──────────────────────
    if args.reason:
        logger.info("Step 3: HermiT 추론기 실행 중...")
        from ontology.reasoner import run_reasoning
        consistent = run_reasoning(onto)
        if not consistent:
            logger.error("  온톨로지 불일치 감지 — 데이터를 확인하세요.")
            sys.exit(1)
    else:
        logger.info("Step 3: 추론기 생략 (--reason 플래그로 활성화)")

    # ── Step 4: 보수행렬 구성 ──────────────────────
    logger.info("Step 4: 보수행렬 구성 중...")
    from nash.payoff import build_n_player_game, build_two_player_game
    games = build_n_player_game(onto, args.agenda_id)

    if not games:
        logger.warning("  게임을 구성할 수 없습니다. 부처별 대안 데이터를 확인하세요.")
        sys.exit(1)

    logger.info("  완료: %d개 게임 구성됨", len(games))

    # ── Step 5: 내시 균형 계산 ────────────────────
    logger.info("Step 5: 내시 균형 계산 중...")
    from nash.solver import solve, format_result

    all_results = []
    for game_key, game in games.items():
        result = solve(game, game_key=game_key)
        all_results.append(result)
        print(format_result(result))

    # ── Step 6: 온톨로지 저장 ─────────────────────
    logger.info("Step 6: 온톨로지 저장 중...")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    from ontology.reasoner import save_ontology
    save_ontology(onto, str(args.output))
    logger.info("  저장 완료: %s", args.output)

    # ── 최종 요약 ────────────────────────────────
    print("\n" + "=" * 60)
    print("  최종 조정 권고안 요약")
    print("=" * 60)
    for res in all_results:
        if res.recommended:
            rec = res.recommended
            p1, p2 = res.player_names
            alts1, alts2 = rec["alt_names"]
            probs1, probs2 = rec["probabilities"]

            top1_idx = max(range(len(probs1)), key=lambda i: probs1[i])
            top2_idx = max(range(len(probs2)), key=lambda i: probs2[i])

            print(f"\n  {p1} vs {p2}")
            print(f"    {p1} 권고 대안: {alts1[top1_idx]} ({probs1[top1_idx]*100:.0f}%)")
            print(f"    {p2} 권고 대안: {alts2[top2_idx]} ({probs2[top2_idx]*100:.0f}%)")
            print(f"    사회 총 효용: {res.social_welfare:.3f}")
    print("=" * 60)


if __name__ == "__main__":
    main()
