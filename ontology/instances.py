"""
ABox(인스턴스) 생성 모듈.

TBox 스키마 위에 실제 부처·의제·대안 데이터를 올린다.
dict 또는 JSON 형태로 외부에서 데이터를 주입할 수 있어
LLM 파이프라인과 직결된다.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from owlready2 import Ontology


def populate_from_dict(onto: Ontology, data: dict[str, Any]) -> None:
    """
    구조화된 dict를 받아 ABox 인스턴스를 온톨로지에 적재한다.

    data 스키마:
    {
      "agenda": {
        "id": str,
        "title": str,
        "severity": int
      },
      "agencies": [
        {
          "id": str,
          "name": str,
          "bias_factor": float,
          "time_urgency": int,
          "budget_influence": float
        }
      ],
      "alternatives": [
        {
          "id": str,
          "name": str,
          "type": "compromise" | "dominant" | "base",
          "utility": float,
          "feasibility": float,
          "cost": float,
          "proposed_by": [str],        # agency id 목록
          "constraints": [
            {"id": str, "type": "legal"|"budget"|"temporal", "desc": str}
          ]
        }
      ],
      "conflicts": [
        [agency_id_a, agency_id_b]     # 갈등 관계 쌍
      ]
    }
    """
    ns = onto  # Owlready2: 클래스·인스턴스는 onto 네임스페이스에서 접근

    # ── 1. 의제 ──────────────────────────────────
    agenda_data = data["agenda"]
    agenda_inst = ns.ConflictAgenda(agenda_data["id"])
    agenda_inst.agendaTitle  = agenda_data["title"]
    agenda_inst.agendaSeverity = agenda_data["severity"]

    # ── 2. 부처 ──────────────────────────────────
    agency_map: dict[str, Any] = {}
    for ag in data["agencies"]:
        inst = ns.GovernmentAgency(ag["id"])
        inst.agencyName           = ag["name"]
        inst.historicalBiasFactor = float(ag.get("bias_factor", 1.0))
        inst.hasTimeUrgency       = int(ag.get("time_urgency", 5))
        inst.budgetInfluence      = float(ag.get("budget_influence", 0.5))
        inst.relatedToAgenda.append(agenda_inst)
        agency_map[ag["id"]] = inst

    # ── 3. 대안 ──────────────────────────────────
    alt_map: dict[str, Any] = {}
    for alt in data["alternatives"]:
        alt_type = alt.get("type", "base")
        if alt_type == "compromise":
            inst = ns.CompromiseAlternative(alt["id"])
        elif alt_type == "dominant":
            inst = ns.DominantAlternative(alt["id"])
        else:
            inst = ns.PolicyAlternative(alt["id"])

        inst.alternativeName  = alt["name"]
        inst.utilityScore     = float(alt.get("utility", 5.0))
        inst.feasibilityScore = float(alt.get("feasibility", 0.5))
        inst.costEstimate     = float(alt.get("cost", 0.0))

        # 대안을 의제에 연결
        agenda_inst.includesAlternative.append(inst)

        # 제약 조건 생성
        for con in alt.get("constraints", []):
            con_type = con.get("type", "legal")
            if con_type == "budget":
                con_inst = ns.BudgetConstraint(con["id"])
            elif con_type == "temporal":
                con_inst = ns.TemporalConstraint(con["id"])
            else:
                con_inst = ns.LegalConstraint(con["id"])
            con_inst.constraintDescription = con.get("desc", "")
            inst.hasConstraint.append(con_inst)

        # 제안 부처 연결
        for agency_id in alt.get("proposed_by", []):
            if agency_id in agency_map:
                agency_map[agency_id].proposesAlternative.append(inst)

        alt_map[alt["id"]] = inst

    # ── 4. 갈등 관계 ─────────────────────────────
    for pair in data.get("conflicts", []):
        a_id, b_id = pair[0], pair[1]
        if a_id in agency_map and b_id in agency_map:
            agency_map[a_id].conflictsWithAgency.append(agency_map[b_id])


def populate_from_json(onto: Ontology, json_path: str | Path) -> None:
    """JSON 파일을 읽어 populate_from_dict 를 호출한다."""
    with open(json_path, encoding="utf-8") as f:
        data = json.load(f)
    populate_from_dict(onto, data)


def load_sample(onto: Ontology) -> None:
    """
    신도시 개발 관련 국토부-환경부 갈등 샘플 데이터를 직접 적재한다.
    JSON 파일 없이도 파이프라인 전체를 테스트할 수 있게 한다.
    """
    sample = {
        "agenda": {
            "id":       "Agenda_NewCity",
            "title":    "수도권 3기 신도시 개발 vs 그린벨트 보전",
            "severity": 8
        },
        "agencies": [
            {
                "id":               "Agency_MOLIT",
                "name":             "국토교통부",
                "bias_factor":      1.21,
                "time_urgency":     8,
                "budget_influence": 0.75
            },
            {
                "id":               "Agency_ME",
                "name":             "환경부",
                "bias_factor":      0.95,
                "time_urgency":     4,
                "budget_influence": 0.55
            },
            {
                "id":               "Agency_PMO",
                "name":             "국무조정실",
                "bias_factor":      1.00,
                "time_urgency":     6,
                "budget_influence": 0.90
            }
        ],
        "alternatives": [
            {
                "id":          "Alt_FullDev",
                "name":        "전면 개발안",
                "type":        "base",
                "utility":     7.5,
                "feasibility": 0.60,
                "cost":        85000.0,
                "proposed_by": ["Agency_MOLIT"],
                "constraints": [
                    {
                        "id":   "Con_Legal_GreenbeltAct",
                        "type": "legal",
                        "desc": "개발제한구역의지정및관리에관한특별조치법 위반 가능성"
                    }
                ]
            },
            {
                "id":          "Alt_EcoCompromise",
                "name":        "친환경 절충 개발안",
                "type":        "compromise",
                "utility":     8.2,
                "feasibility": 0.78,
                "cost":        72000.0,
                "proposed_by": ["Agency_PMO"],
                "constraints": [
                    {
                        "id":   "Con_Budget_EcoFund",
                        "type": "budget",
                        "desc": "생태 보상 기금 3000억 추가 필요"
                    },
                    {
                        "id":   "Con_Temporal_EIA",
                        "type": "temporal",
                        "desc": "환경영향평가 추가 소요: 18개월"
                    }
                ]
            },
            {
                "id":          "Alt_Conservation",
                "name":        "보전 우선안",
                "type":        "base",
                "utility":     5.1,
                "feasibility": 0.92,
                "cost":        12000.0,
                "proposed_by": ["Agency_ME"],
                "constraints": []
            },
            {
                "id":          "Alt_BrownfieldRedv",
                "name":        "구도심 재개발 대체안",
                "type":        "dominant",
                "utility":     8.8,
                "feasibility": 0.65,
                "cost":        68000.0,
                "proposed_by": ["Agency_MOLIT", "Agency_ME"],
                "constraints": [
                    {
                        "id":   "Con_Legal_UrbanPlan",
                        "type": "legal",
                        "desc": "도시재정비촉진특별법 개정 필요"
                    }
                ]
            }
        ],
        "conflicts": [
            ["Agency_MOLIT", "Agency_ME"]
        ]
    }
    populate_from_dict(onto, sample)
