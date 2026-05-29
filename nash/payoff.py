"""
온톨로지 인스턴스 → 보수행렬(Payoff Matrix) 변환 모듈.

각 부처(player)의 전략(대안)별 효용값을 온톨로지에서 읽어
nashpy가 소비할 수 있는 numpy 행렬로 변환한다.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from owlready2 import Ontology


@dataclass
class GameSetup:
    """내시 게임 구성 정보."""
    players:      list[str]                # 부처 IRI 또는 이름
    strategies:   list[list[str]]          # players[i]의 대안 목록
    payoff_mats:  list[np.ndarray]         # players 수만큼의 보수행렬
    alt_names:    list[list[str]]          # 대안 한글명 (출력용)
    player_names: list[str]               # 부처 한글명 (출력용)


def _agency_payoff(agency, alternative, shared_alts: list) -> float:
    """
    특정 부처가 특정 대안에 대해 느끼는 보수값.

    공식:
        payoff = utility × feasibility × (1 / bias_factor) × urgency_weight

    urgency_weight = 1 + (time_urgency - 5) × 0.04  (5 기준 ±20%)
    """
    utility     = alternative.utilityScore     or 5.0
    feasibility = alternative.feasibilityScore or 0.5
    bias        = agency.historicalBiasFactor   or 1.0
    urgency     = agency.hasTimeUrgency         or 5

    urgency_weight = 1.0 + (urgency - 5) * 0.04

    # 부처가 직접 제안한 대안이면 소폭 인센티브 (+10%)
    ownership_bonus = 1.10 if alternative in (agency.proposesAlternative or []) else 1.0

    return utility * feasibility * (1.0 / bias) * urgency_weight * ownership_bonus


def build_two_player_game(onto: Ontology,
                           agency_a_id: str,
                           agency_b_id: str) -> GameSetup:
    """
    두 부처 간 2인 게임 보수행렬을 구성한다.

    두 부처가 각각 '제안한 대안' 집합을 전략으로 삼고,
    공통 대안(절충안 등)은 양측 전략에 포함된다.
    """
    agency_a = onto.search_one(iri=f"*{agency_a_id}")
    agency_b = onto.search_one(iri=f"*{agency_b_id}")

    if agency_a is None or agency_b is None:
        raise ValueError(f"부처를 온톨로지에서 찾을 수 없음: {agency_a_id}, {agency_b_id}")

    # 전략 수집: 각 부처 제안 대안 + 공유 대안(절충안)
    alts_a = list(agency_a.proposesAlternative or [])
    alts_b = list(agency_b.proposesAlternative or [])

    # 공유 대안: 두 부처 모두 제안한 대안
    shared = [a for a in alts_a if a in alts_b]
    unique_a = [a for a in alts_a if a not in alts_b]
    unique_b = [a for a in alts_b if a not in alts_a]

    # A의 전략 집합 = 고유안 + 공유안
    strats_a = unique_a + shared
    # B의 전략 집합 = 고유안 + 공유안
    strats_b = unique_b + shared

    if not strats_a or not strats_b:
        raise ValueError("부처 중 하나 이상에 대안이 없습니다.")

    rows = len(strats_a)
    cols = len(strats_b)

    mat_a = np.zeros((rows, cols))
    mat_b = np.zeros((rows, cols))

    for i, alt_a in enumerate(strats_a):
        for j, alt_b in enumerate(strats_b):
            # A가 alt_a를 선택하고, B가 alt_b를 선택했을 때
            # → A의 보수: alt_a 기준 A의 효용
            # → B의 보수: alt_b 기준 B의 효용
            # (zero-sum이 아닌 mixed-motive 게임)
            mat_a[i, j] = _agency_payoff(agency_a, alt_a, strats_a + strats_b)
            mat_b[i, j] = _agency_payoff(agency_b, alt_b, strats_a + strats_b)

    return GameSetup(
        players=[agency_a_id, agency_b_id],
        strategies=[
            [a.name for a in strats_a],
            [a.name for a in strats_b],
        ],
        payoff_mats=[mat_a, mat_b],
        alt_names=[
            [a.alternativeName or a.name for a in strats_a],
            [a.alternativeName or a.name for a in strats_b],
        ],
        player_names=[
            agency_a.agencyName or agency_a_id,
            agency_b.agencyName or agency_b_id,
        ],
    )


def build_n_player_game(onto: Ontology, agenda_id: str) -> dict[str, GameSetup]:
    """
    갈등 의제에 연관된 모든 부처 쌍에 대해 2인 게임을 구성한다.
    N인 게임을 2인 게임 쌍의 집합으로 근사한다.
    """
    agenda = onto.search_one(iri=f"*{agenda_id}")
    if agenda is None:
        raise ValueError(f"의제를 찾을 수 없음: {agenda_id}")

    # 의제에 연관된 부처 목록
    agencies = list(onto.GovernmentAgency.instances())
    related = [ag for ag in agencies
               if agenda in (ag.relatedToAgenda or [])]

    games: dict[str, GameSetup] = {}
    for i in range(len(related)):
        for j in range(i + 1, len(related)):
            a_id = related[i].name
            b_id = related[j].name
            try:
                game = build_two_player_game(onto, a_id, b_id)
                games[f"{a_id}_vs_{b_id}"] = game
            except ValueError as e:
                print(f"  [경고] {a_id} vs {b_id} 게임 구성 실패: {e}")

    return games
