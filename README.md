# MBTI Interview Streamlit App

서술형 1차 인터뷰와 맞춤형 2차 질문을 통해 MBTI 성향 리포트를 생성하는 Streamlit 앱입니다.

## 로컬 실행

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run streamlit_app.py
```

`.streamlit/secrets.toml` 또는 환경변수에 아래 값을 넣어 두면 사이드바에 키를 입력하지 않아도 됩니다.

```toml
OPENAI_API_KEY = "sk-..."
```

## Streamlit Community Cloud 배포

1. 이 저장소를 GitHub에 푸시합니다.
2. Streamlit Community Cloud에서 새 앱을 생성합니다.
3. Repository는 `elixirevo/toy-mbti-llm`, Branch는 `main`, Main file path는 `streamlit_app.py`로 지정합니다.
4. Advanced settings에서 Python 버전은 `3.12`를 선택합니다.
5. Secrets에 아래 내용을 추가합니다.

```toml
OPENAI_API_KEY = "sk-..."
```

배포 후에는 앱이 secrets의 API 키를 기본으로 사용하고, 필요하면 사용자가 자신의 키를 사이드바에 직접 입력해 덮어쓸 수 있습니다.
