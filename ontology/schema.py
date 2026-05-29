"""
TBox(스키마) 정의 모듈.

온톨로지의 클래스 계층과 속성을 코드로 선언한다.
Protégé 없이 Owlready2 ORM 방식으로 직접 작성한다.
"""
from owlready2 import (
    get_ontology, Thing, ObjectProperty, DataProperty,
    FunctionalProperty, TransitiveProperty, SymmetricProperty,
    AllDisjoint, sync_reasoner
)

ONTOLOGY_IRI = "http://pmo.kr/nash_conflict.owl"


def build_tbox() -> object:
    """TBox를 정의하고 onto 객체를 반환한다."""
    onto = get_ontology(ONTOLOGY_IRI)

    with onto:
        # ──────────────────────────────────────────
        # 1. 핵심 클래스 계층
        # ──────────────────────────────────────────

        class GovernmentAgency(Thing):
            """정부 부처 / 기관."""

        class ConflictAgenda(Thing):
            """부처 간 갈등 의제."""

        class PolicyAlternative(Thing):
            """정책 대안 (전략)."""

        class CompromiseAlternative(PolicyAlternative):
            """절충안: 양측이 일부 양보한 대안."""

        class DominantAlternative(PolicyAlternative):
            """우세안: 파레토 개선이 가능한 대안."""

        class Constraint(Thing):
            """대안에 부과되는 제약 조건."""

        class LegalConstraint(Constraint):
            """법률·규정 기반 제약."""

        class BudgetConstraint(Constraint):
            """예산 기반 제약."""

        class TemporalConstraint(Constraint):
            """시간·기한 기반 제약."""

        # 상호 배타적 최상위 클래스 선언
        AllDisjoint([GovernmentAgency, ConflictAgenda, PolicyAlternative, Constraint])

        # ──────────────────────────────────────────
        # 2. Object Properties (관계)
        # ──────────────────────────────────────────

        class proposesAlternative(ObjectProperty):
            """부처가 제안하는 정책 대안."""
            domain = [GovernmentAgency]
            range  = [PolicyAlternative]

        class hasConstraint(ObjectProperty):
            """대안에 부과된 제약 조건."""
            domain = [PolicyAlternative]
            range  = [Constraint]

        class conflictsWithAgency(ObjectProperty, SymmetricProperty):
            """두 부처 간 갈등 관계 (대칭)."""
            domain = [GovernmentAgency]
            range  = [GovernmentAgency]

        class relatedToAgenda(ObjectProperty):
            """부처가 관련된 갈등 의제."""
            domain = [GovernmentAgency]
            range  = [ConflictAgenda]

        class includesAlternative(ObjectProperty):
            """갈등 의제가 포함하는 대안 후보."""
            domain = [ConflictAgenda]
            range  = [PolicyAlternative]

        class dominates(ObjectProperty, TransitiveProperty):
            """대안 A가 대안 B를 파레토 우세."""
            domain = [PolicyAlternative]
            range  = [PolicyAlternative]

        # ──────────────────────────────────────────
        # 3. Data Properties (속성값)
        # ──────────────────────────────────────────

        class agencyName(DataProperty, FunctionalProperty):
            """부처 한글명."""
            domain = [GovernmentAgency]
            range  = [str]

        class historicalBiasFactor(DataProperty, FunctionalProperty):
            """과거 이익 과대평가 편향 계수 (1.0 = 중립, >1 = 과대평가)."""
            domain = [GovernmentAgency]
            range  = [float]

        class hasTimeUrgency(DataProperty, FunctionalProperty):
            """시간 임박도 (1-10, 10 = 매우 긴박)."""
            domain = [GovernmentAgency]
            range  = [int]

        class budgetInfluence(DataProperty, FunctionalProperty):
            """예산 협상력 지수 (0.0-1.0)."""
            domain = [GovernmentAgency]
            range  = [float]

        class alternativeName(DataProperty, FunctionalProperty):
            """대안 명칭."""
            domain = [PolicyAlternative]
            range  = [str]

        class utilityScore(DataProperty, FunctionalProperty):
            """대안의 사회적 효용 점수 (0.0-10.0)."""
            domain = [PolicyAlternative]
            range  = [float]

        class feasibilityScore(DataProperty, FunctionalProperty):
            """대안의 실현 가능성 (0.0-1.0)."""
            domain = [PolicyAlternative]
            range  = [float]

        class costEstimate(DataProperty, FunctionalProperty):
            """대안 이행 비용 (억 원 단위)."""
            domain = [PolicyAlternative]
            range  = [float]

        class agendaTitle(DataProperty, FunctionalProperty):
            """갈등 의제 제목."""
            domain = [ConflictAgenda]
            range  = [str]

        class agendaSeverity(DataProperty, FunctionalProperty):
            """갈등 심각도 (1-10)."""
            domain = [ConflictAgenda]
            range  = [int]

        class constraintDescription(DataProperty, FunctionalProperty):
            """제약 조건 설명."""
            domain = [Constraint]
            range  = [str]

    return onto
