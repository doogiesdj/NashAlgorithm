"""
HermiT 추론기 래퍼.

owlready2 내장 HermiT를 호출해 온톨로지 일관성 검사와
추론된 속성값 확장을 수행한다.
"""
from __future__ import annotations

import logging

from owlready2 import Ontology, sync_reasoner_pellet, sync_reasoner

logger = logging.getLogger(__name__)


def run_reasoning(onto: Ontology, infer_properties: bool = True) -> bool:
    """
    HermiT 추론기를 실행한다.

    Returns:
        True  = 온톨로지 일관성 검증 통과
        False = 불일치(Inconsistency) 감지
    """
    try:
        with onto:
            sync_reasoner(infer_property_values=infer_properties)
        logger.info("HermiT 추론 완료 — 온톨로지 일관성 확인됨")
        return True
    except Exception as exc:
        logger.error("추론기 오류 또는 불일치 감지: %s", exc)
        return False


def check_consistency(onto: Ontology) -> bool:
    """온톨로지 일관성만 검사한다 (속성값 추론 없이)."""
    return run_reasoning(onto, infer_properties=False)


def get_inferred_classes(onto: Ontology, instance_name: str) -> list[str]:
    """
    주어진 인스턴스의 추론된 클래스 목록을 반환한다.
    추론기 실행 후 호출해야 정확하다.
    """
    inst = onto.search_one(iri=f"*{instance_name}")
    if inst is None:
        return []
    return [cls.name for cls in inst.is_a if hasattr(cls, "name")]


def save_ontology(onto: Ontology, path: str) -> None:
    """추론 완료된 온톨로지를 RDF/XML 포맷으로 저장한다."""
    onto.save(file=path, format="rdfxml")
    logger.info("온톨로지 저장 완료: %s", path)
