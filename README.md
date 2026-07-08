# ITO/Ag/ITO CD Bias Wet Etch Simulator

Streamlit 기반 ITO/Ag/ITO wet etch CD Bias 애니메이션 시뮬레이터입니다.

## 실행

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 주요 기능

- ITO/Ag/ITO 두께 입력
- PR 두께, taper angle, adhesion 지수 입력
- Etchant diffusion / convection / surface reaction 조건 입력
- Glass 상부→하부 5분할 Zone별 flow factor 입력
- 전체 공정시간 애니메이션 재생
- COMSOL-style concentration field, velocity streamline, moving geometry 표시
