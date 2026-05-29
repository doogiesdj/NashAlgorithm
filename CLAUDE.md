# 온톨로지 기반 AI 내시 알고리즘 (Ontology-Based AI Nash Algorithm)

## 프로젝트 개요

정부 부처 간 정책 갈등을 온톨로지로 모델링하고, 내시 균형(Nash Equilibrium)으로 최적 조정안을 도출하는 AI 시스템.

GUI 도구(Protégé) 없이 **Python 코드로 TBox(스키마)와 ABox(인스턴스)를 직렬 개발**하는 방식을 채택.

---

## 기술 스택

| 역할 | 라이브러리 |
|------|-----------|
| 온톨로지 ORM | `owlready2` |
| 추론기 | HermiT (owlready2 내장) |
| 내시 균형 계산 | `nashpy`, `scipy`, `numpy` |
| LLM 파싱 | `anthropic` (Claude API) |
| 직렬화 | RDF/XML (.owl) |

---

## 프로젝트 구조

```
NashAlgorithm/
├── CLAUDE.md                   # 이 파일 - 프로젝트 문서
├── requirements.txt
├── main.py                     # 통합 진입점
│
├── ontology/                   # 온톨로지 레이어
│   ├── schema.py               # TBox: 클래스 + 속성 정의
│   ├── instances.py            # ABox: 인스턴스 생성 및 데이터 적재
│   └── reasoner.py             # HermiT 추론기 래퍼
│
├── nash/                       # 게임이론 레이어
│   ├── payoff.py               # 온톨로지 → 보수행렬 변환
│   └── solver.py               # 내시 균형 계산 엔진
│
├── pipeline/                   # 데이터 파이프라인
│   ├── llm_parser.py           # LLM으로 정책문서 → JSON 구조화
│   └── data_loader.py          # JSON → ABox 자동 적재
│
├── data/
│   └── sample_agenda.json      # 샘플 갈등 의제 데이터
│
└── output/                     # 생성된 .owl 파일 저장
```

---

## 핵심 온톨로지 설계 (TBox)

### 클래스 계층

```
owl:Thing
├── GovernmentAgency          # 정부 부처
├── ConflictAgenda            # 갈등 의제
├── PolicyAlternative         # 정책 대안
│   ├── CompromiseAlternative # 절충안
│   └── DominantAlternative   # 우세안
└── Constraint                # 제약 조건
    ├── LegalConstraint       # 법적 제약
    ├── BudgetConstraint      # 예산 제약
    └── TemporalConstraint    # 시간 제약
```

### 핵심 속성 (Properties)

| 속성명 | 종류 | 도메인 → 레인지 | 설명 |
|--------|------|----------------|------|
| `proposesAlternative` | ObjectProperty | Agency → Alternative | 부처가 제안하는 대안 |
| `hasConstraint` | ObjectProperty | Alternative → Constraint | 대안의 제약 조건 |
| `conflictsWithAgency` | ObjectProperty | Agency → Agency | 갈등 관계 |
| `historicalBiasFactor` | DataProperty | Agency → float | 과거 이익 과대평가 편향 계수 |
| `hasTimeUrgency` | DataProperty | Agency → int(1-10) | 시간 임박도 |
| `utilityScore` | DataProperty | Alternative → float | 대안의 효용 점수 |
| `feasibilityScore` | DataProperty | Alternative → float | 대안의 실현 가능성 |

---

## 내시 균형 계산 방식

### 보수행렬(Payoff Matrix) 구성

온톨로지 인스턴스에서 각 부처의 전략(대안)별 효용값을 추출해 행렬을 구성:

```
Player 1 (부처 A) × Player 2 (부처 B) → 보수행렬
```

각 셀의 값은:
```
payoff(agency_i, alternative_j) = utilityScore(j)
                                  × (1 / historicalBiasFactor(i))
                                  × feasibilityScore(j)
```

### 균형 탐색 알고리즘

- **2인 게임**: Lemke-Howson (`nashpy`)
- **N인 게임**: Support Enumeration (`nashpy`) + 필터링
- **혼합 전략**: 확률 분포로 균형점 반환

---

## 개발 원칙

1. **직렬 개발**: TBox 정의 → ABox 적재 → 추론 → Nash 계산을 단일 파이썬 파이프라인으로 실행
2. **버전 관리 친화적**: 모든 스키마와 데이터는 코드(.py)로 관리, .owl은 생성 아티팩트
3. **LLM 연동**: `pipeline/llm_parser.py`가 정책 문서 → 구조화 JSON → ABox 자동 변환
4. **확장 가능**: 부처 수, 대안 수, 제약 조건 추가 시 ABox만 수정

---

## 실행 방법

```bash
# 의존성 설치
pip install -r requirements.txt

# 전체 파이프라인 실행
python main.py

# 특정 갈등 의제 분석
python main.py --agenda data/sample_agenda.json

# 추론기 포함 실행
python main.py --reason
```

---

## 개발 현황

- [ ] TBox 스키마 정의 (`ontology/schema.py`)
- [ ] ABox 인스턴스 생성 (`ontology/instances.py`)
- [ ] HermiT 추론기 연동 (`ontology/reasoner.py`)
- [ ] 보수행렬 빌더 (`nash/payoff.py`)
- [ ] 내시 균형 솔버 (`nash/solver.py`)
- [ ] LLM 파서 (`pipeline/llm_parser.py`)
- [ ] 통합 진입점 (`main.py`)
