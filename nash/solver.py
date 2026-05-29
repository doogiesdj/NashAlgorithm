"""
내시 균형 계산 엔진.

nashpy 라이브러리를 사용해 순수·혼합 전략 내시 균형을 탐색하고
결과를 해석 가능한 형태로 반환한다.
"""
from __future__ import annotations

from dataclasses import dataclass

import nashpy as nash
import numpy as np

from nash.payoff import GameSetup


@dataclass
class NashResult:
    """내시 균형 탐색 결과."""
    game_key:       str
    player_names:   list[str]
    equilibria:     list[dict]      # [{"probabilities": [...], "alt_names": [...]}]
    recommended:    dict | None     # 가장 높은 사회 효용의 균형점
    social_welfare: float           # 권고 균형점에서의 사회 총 효용


def solve(game: GameSetup, game_key: str = "game") -> NashResult:
    """
    GameSetup으로부터 내시 균형을 탐색한다.

    지원 알고리즘:
    - Support Enumeration (nashpy 기본)
    - Vertex Enumeration (LP 기반, 순수전략 포함)
    """
    A = game.payoff_mats[0]
    B = game.payoff_mats[1]

    nf_game = nash.Game(A, B)
    equilibria_raw = []

    # 1차: Support Enumeration
    try:
        for eq in nf_game.support_enumeration():
            sigma1, sigma2 = eq
            if _is_valid_equilibrium(sigma1, sigma2):
                equilibria_raw.append((sigma1, sigma2))
    except Exception:
        pass

    # 2차: 결과 없으면 Vertex Enumeration으로 재시도
    if not equilibria_raw:
        try:
            for eq in nf_game.vertex_enumeration():
                sigma1, sigma2 = eq
                if _is_valid_equilibrium(sigma1, sigma2):
                    equilibria_raw.append((sigma1, sigma2))
        except Exception:
            pass

    if not equilibria_raw:
        return NashResult(
            game_key=game_key,
            player_names=game.player_names,
            equilibria=[],
            recommended=None,
            social_welfare=0.0,
        )

    # 균형점 포맷 변환 + 사회 효용 계산
    equilibria_fmt = []
    for sigma1, sigma2 in equilibria_raw:
        welfare = _social_welfare(A, B, sigma1, sigma2)
        eq_info = {
            "probabilities": [sigma1.tolist(), sigma2.tolist()],
            "alt_names":     game.alt_names,
            "social_welfare": welfare,
            "pure_strategy": _is_pure(sigma1) and _is_pure(sigma2),
            "pure_indices":  (_pure_index(sigma1), _pure_index(sigma2)),
        }
        equilibria_fmt.append(eq_info)

    # 사회 효용 최대 균형점을 권고안으로 선택
    best = max(equilibria_fmt, key=lambda x: x["social_welfare"])

    return NashResult(
        game_key=game_key,
        player_names=game.player_names,
        equilibria=equilibria_fmt,
        recommended=best,
        social_welfare=best["social_welfare"],
    )


def _is_valid_equilibrium(sigma1: np.ndarray, sigma2: np.ndarray) -> bool:
    """확률 벡터가 유효한지 확인 (합 ≈ 1, 비음수)."""
    return (
        len(sigma1) > 0
        and len(sigma2) > 0
        and abs(sigma1.sum() - 1.0) < 1e-6
        and abs(sigma2.sum() - 1.0) < 1e-6
        and (sigma1 >= -1e-9).all()
        and (sigma2 >= -1e-9).all()
    )


def _social_welfare(A: np.ndarray, B: np.ndarray,
                    sigma1: np.ndarray, sigma2: np.ndarray) -> float:
    """혼합전략 프로파일에서의 사회 총 효용 (A+B 행렬 기대값 합)."""
    payoff_a = float(sigma1 @ A @ sigma2)
    payoff_b = float(sigma1 @ B @ sigma2)
    return payoff_a + payoff_b


def _is_pure(sigma: np.ndarray, tol: float = 1e-6) -> bool:
    """확률 벡터가 순수 전략인지 판별."""
    return bool((sigma > 1 - tol).any())


def _pure_index(sigma: np.ndarray) -> int | None:
    """순수 전략이면 선택된 인덱스, 아니면 None."""
    if _is_pure(sigma):
        return int(np.argmax(sigma))
    return None


def format_result(result: NashResult) -> str:
    """결과를 사람이 읽기 쉬운 텍스트로 변환한다."""
    lines = []
    lines.append(f"\n{'='*60}")
    lines.append(f"  게임: {result.game_key}")
    lines.append(f"  플레이어: {' vs '.join(result.player_names)}")
    lines.append(f"  발견된 내시 균형 수: {len(result.equilibria)}")
    lines.append(f"{'='*60}")

    if result.recommended is None:
        lines.append("  [결과] 내시 균형을 찾지 못했습니다.")
        return "\n".join(lines)

    rec = result.recommended
    lines.append(f"\n  ★ 권고 균형점 (사회 효용 최대: {rec['social_welfare']:.3f})")
    lines.append(f"  전략 유형: {'순수 전략' if rec['pure_strategy'] else '혼합 전략'}")

    for player_idx, (player, probs, alt_ns) in enumerate(
        zip(result.player_names, rec["probabilities"], rec["alt_names"])
    ):
        lines.append(f"\n  [{player}]")
        for alt_name, prob in zip(alt_ns, probs):
            if prob > 1e-6:
                lines.append(f"    - {alt_name}: {prob*100:.1f}%")

    if len(result.equilibria) > 1:
        lines.append(f"\n  (전체 {len(result.equilibria)}개 균형점 중 사회효용 최대 선택)")

    lines.append(f"{'='*60}\n")
    return "\n".join(lines)
