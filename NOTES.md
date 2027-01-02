# 작업 노트

마지막 업데이트: 2027-01-01

## 수정한 것 (2027-01-01)

- **노트북 E를 Part 2로 이동:** `E_part2_link.ipynb`는 Part 2 모델의 변수를 점검하는 내용이라 [Automated-Credit-Risk-Monitoring](https://github.com/HamSeowon/Automated-Credit-Risk-Monitoring)의 `notebooks/variable_check.ipynb`로 옮겼다. 결과 CSV는 그쪽의 `results/variable_iv.csv`.
- **노트북 H 이름 변경:** `H_2017.ipynb` → `E_2017_case_study.ipynb`. 이제 노트북이 A~E로 이어진다.
- **결과 파일 이름 변경:** `results/analysis/H_*` 6개 → `E_*`. 노트북 코드, README 링크, `sql/build_tables.py` 주석도 맞췄다.
- **노트북 E 확장:** 세 가지 외부 충격 비교를 추가하고 이름을 `E_external_shocks.ipynb`로 바꿨다. 2017년 분석은 2부로 남겼고 결과는 그대로다.
- **README:** 중심 질문을 "부도는 언제 실제 손실이 되는가?"로 바꾸고 핵심 결과를 다시 정리했다.

## 할 일

### 1. 데이터가 있는 컴퓨터에서 먼저 할 것

- [x] `E_external_shocks.ipynb`를 다시 실행해 `E_*` 파일이 제대로 저장되는지 확인

### 2. 대시보드

- [ ] `dashboard/SPEC.md`대로 Power BI 4페이지 만들기 (집계 CSV만 있으면 되고 원본 데이터는 필요 없음)
- [ ] SPEC 5장의 기대값과 비교
- [ ] README에 스크린샷 4장을 넣고 "In progress" 문구 지우기

### 3. 노트북 E (완료)

- [x] 질문을 "2.5 times"로 수정하고, 2016년 대출도 허리케인의 영향을 받았다는 한계 추가
- [x] 금융위기, 허리케인, 코로나 비교 추가: 상승 폭, 정점, 회복 기간, 주별 차이, 48개월 뒤 결과
- [x] 주별 집값(FHFA)과 실업률(FRED) 데이터 추가: `sql/get_state_macro.py` → `state_macro.csv`
- [ ] 결론 문구 직접 검토 (Claude가 초안 작성)

### 4. 노트북 E 추가 후보

- [ ] 코로나 부도 중 48개월 뒤에도 남아 있는 51%의 이후 결과
- 유예와 집값 상승이 함께 일어났으므로 유예가 손실을 막았다고 단정하지 않는다.

### 5. 추가 분석 후보: 2022~2023년 대출의 부도 증가

- [ ] 원인 분석과 노트북 B 해석에 추가
- 유예·재해 기간을 빼도 2022년 대출의 36개월 부도율은 2.46%로, 2009~2021년 대출(0.60~1.17%)의 2배가 넘는다.
- 2023년 대출은 24개월 차에 1.52%로 2022년(1.38%)보다 높다.

### 6. Part 2

부도 라벨 수정과 재학습이 필요하다. 자세한 내용은 Part 2 저장소의 `progress.md`에 있다.
