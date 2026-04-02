from __future__ import annotations

import os

import streamlit as st

from mbti_core import (
    AXIS_METADATA,
    AXIS_ORDER,
    DEFAULT_MODEL_NAME,
    DEFAULT_NUM_FOLLOW_UP_QUESTIONS,
    FIRST_STAGE_QUESTIONS,
    GeneratedQuestion,
    MODEL_OPTIONS,
    UserProfile,
    complete_interview,
    dump_model,
    prepare_interview,
    validate_model,
)


st.set_page_config(page_title="MBTI Interview", layout="wide")


def reset_state() -> None:
    keys = list(st.session_state.keys())
    for key in keys:
        del st.session_state[key]


def init_state() -> None:
    for question in FIRST_STAGE_QUESTIONS:
        st.session_state.setdefault(f"first_{question['id']}", "")

    st.session_state.setdefault("preparation_data", None)
    st.session_state.setdefault("result_data", None)


def get_default_api_key() -> str:
    try:
        secret_api_key = st.secrets.get("OPENAI_API_KEY", "").strip()
    except Exception:
        secret_api_key = ""

    return secret_api_key or os.getenv("OPENAI_API_KEY", "").strip()


def render_profile(profile_data: dict) -> None:
    st.subheader("1차 분석 요약")
    st.write(profile_data["summary"])

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**사회적 반응 패턴**")
        st.write(profile_data["social_style"])
        st.markdown("**에너지 패턴**")
        st.write(profile_data["energy_pattern"])
        st.markdown("**의사결정 방식**")
        st.write(profile_data["decision_style"])
    with col2:
        st.markdown("**계획/변수 대응**")
        st.write(profile_data["planning_style"])
        st.markdown("**갈등 대응 방식**")
        st.write(profile_data["conflict_style"])
        st.markdown("**반복 패턴**")
        for item in profile_data["notable_patterns"]:
            st.write(f"- {item}")

    ambiguity_points = profile_data.get("ambiguity_points", [])
    if ambiguity_points:
        st.markdown("**추가 확인이 필요한 지점**")
        for item in ambiguity_points:
            st.write(f"- {item}")


def render_axis_scores(axis_scores: dict[str, float]) -> None:
    st.subheader("축별 점수")
    columns = st.columns(len(AXIS_ORDER))

    for column, tag in zip(columns, AXIS_ORDER):
        metadata = AXIS_METADATA[tag]
        score = axis_scores[tag]
        with column:
            st.metric(metadata["label"], f"{score:+.2f}")
            st.caption(
                f"{metadata['negative_letter']} <-> {metadata['positive_letter']}"
            )
            st.caption(metadata["description"])


def render_result(result_data: dict) -> None:
    report = result_data["final_report"]

    st.subheader("최종 결과")
    st.metric("예상 MBTI", result_data["final_type"])
    st.write(report["summary"])

    render_axis_scores(result_data["axis_scores"])

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("**강점**")
        for item in report["strengths"]:
            st.write(f"- {item}")
    with col2:
        st.markdown("**주의할 점**")
        for item in report["cautions"]:
            st.write(f"- {item}")
    with col3:
        st.markdown("**성장 팁**")
        for item in report["growth_tips"]:
            st.write(f"- {item}")

    with st.expander("답변 근거 보기"):
        for analysis in result_data["answer_analyses"]:
            metadata = AXIS_METADATA[analysis["purpose_tag"]]
            st.markdown(f"**{analysis['question_id']} · {metadata['label']}**")
            st.write(f"점수 힌트: {analysis['score_hint']:+.2f}")
            st.write(f"신뢰도: {analysis['confidence']:.2f}")
            if analysis["evidence"]:
                st.write("근거:")
                for item in analysis["evidence"]:
                    st.write(f"- {item}")
            if analysis["contradictions"]:
                st.write("상충 요소:")
                for item in analysis["contradictions"]:
                    st.write(f"- {item}")


init_state()

st.title("MBTI 서술형 인터뷰")
st.caption("1차 서술형 답변을 바탕으로 2차 맞춤 질문을 생성하고, 최종 성향 리포트를 만듭니다.")

with st.sidebar:
    st.header("설정")
    selected_model = st.selectbox(
        "모델 선택",
        options=MODEL_OPTIONS + ["직접 입력"],
        index=MODEL_OPTIONS.index(DEFAULT_MODEL_NAME),
    )
    custom_model_name = ""
    if selected_model == "직접 입력":
        custom_model_name = st.text_input("커스텀 모델명", value=DEFAULT_MODEL_NAME)
    model_name = custom_model_name.strip() if selected_model == "직접 입력" else selected_model
    default_api_key = get_default_api_key()
    api_key_input = st.text_input(
        "OpenAI API Key (선택)",
        type="password",
        help="비워두면 Streamlit secrets 또는 OPENAI_API_KEY 환경변수를 사용합니다.",
    ).strip()
    api_key = api_key_input or default_api_key
    if default_api_key:
        st.caption("배포 환경에 저장된 OpenAI API 키를 기본값으로 사용합니다.")
    else:
        st.caption("배포 시에는 Streamlit secrets에 OPENAI_API_KEY를 설정하면 편합니다.")
    num_questions = st.slider(
        "2차 질문 개수",
        min_value=4,
        max_value=6,
        value=DEFAULT_NUM_FOLLOW_UP_QUESTIONS,
    )
    if st.button("처음부터 다시 시작", use_container_width=True):
        reset_state()
        st.rerun()

st.subheader("1차 인터뷰")

with st.form("first_stage_form"):
    for index, question in enumerate(FIRST_STAGE_QUESTIONS, start=1):
        st.markdown(f"**질문 {index}. {question['id']}**")
        st.write(question["text"])
        st.text_area(
            "답변",
            key=f"first_{question['id']}",
            height=140,
            label_visibility="collapsed",
            placeholder="최근 실제 경험을 중심으로 구체적으로 적어 주세요.",
        )

    first_stage_submitted = st.form_submit_button(
        "1차 분석 후 2차 질문 생성",
        use_container_width=True,
    )

if first_stage_submitted:
    first_stage_answers = {
        question["id"]: st.session_state[f"first_{question['id']}"]
        for question in FIRST_STAGE_QUESTIONS
    }

    if not model_name:
        st.error("모델명을 입력해 주세요.")
    elif not api_key:
        st.error("OpenAI API 키를 입력해 주세요.")
    else:
        try:
            with st.spinner("1차 답변을 분석하고 2차 질문을 만드는 중입니다..."):
                preparation = prepare_interview(
                    first_stage_answers=first_stage_answers,
                    num_questions=num_questions,
                    model_name=model_name,
                    api_key=api_key,
                )

            st.session_state["preparation_data"] = dump_model(preparation)
            st.session_state["result_data"] = None

            for question in preparation.follow_up_questions:
                st.session_state[f"follow_{question.id}"] = ""
        except Exception as exc:
            st.error(f"1차 분석 중 오류가 발생했습니다: {exc}")

preparation_data = st.session_state.get("preparation_data")

if preparation_data:
    render_profile(preparation_data["user_profile"])

    st.subheader("2차 인터뷰")
    st.caption("1차 응답에서 애매했던 지점을 더 구체적으로 확인합니다.")

    follow_up_questions = preparation_data["follow_up_questions"]

    with st.form("follow_up_form"):
        for question in follow_up_questions:
            metadata = AXIS_METADATA[question["purpose_tag"]]
            st.markdown(f"**{question['id']}**")
            st.write(question["question_text"])
            st.caption(f"질문 의도: {question['why_this_question']}")
            st.caption(f"분석 축: {metadata['label']}")
            st.text_area(
                "답변",
                key=f"follow_{question['id']}",
                height=120,
                label_visibility="collapsed",
                placeholder="구체적인 사례, 당시 판단 기준, 실제 행동을 적어 주세요.",
            )

        follow_up_submitted = st.form_submit_button(
            "최종 리포트 생성",
            use_container_width=True,
        )

    if follow_up_submitted:
        follow_up_answers = {
            question["id"]: st.session_state[f"follow_{question['id']}"]
            for question in follow_up_questions
        }

        if not model_name:
            st.error("모델명을 입력해 주세요.")
        elif not api_key:
            st.error("OpenAI API 키를 입력해 주세요.")
        else:
            try:
                user_profile = validate_model(UserProfile, preparation_data["user_profile"])
                questions = [
                    validate_model(GeneratedQuestion, item)
                    for item in follow_up_questions
                ]

                with st.spinner("2차 답변을 분석해 최종 리포트를 생성하는 중입니다..."):
                    result = complete_interview(
                        user_profile=user_profile,
                        follow_up_questions=questions,
                        follow_up_answers=follow_up_answers,
                        model_name=model_name,
                        api_key=api_key,
                    )

                st.session_state["result_data"] = dump_model(result)
            except Exception as exc:
                st.error(f"최종 리포트 생성 중 오류가 발생했습니다: {exc}")

result_data = st.session_state.get("result_data")
if result_data:
    render_result(result_data)
