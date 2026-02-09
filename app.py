import streamlit as st
import pandas as pd
import datetime
import plotly.express as px
import google.generativeai as genai

# 페이지 기본 설정
st.set_page_config(page_title="Me, Inc. 대시보드", layout="wide")

# rerun 직후(성공 저장된 경우) 메시지/풍선 표시 → 표시 후 초기화
if st.session_state.get("success_message"):
    st.success(st.session_state["success_message"])
    st.balloons()
    st.session_state["success_message"] = None


def verify_image(image_file, today_date: str):
    """Gemini 2.0 Flash로 이미지가 자기계발 관련 인증샷인지 판별."""
    api_key = st.secrets.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "verified": False,
            "reason": "GOOGLE_API_KEY가 설정되어 있지 않아 자동 검증에 실패했습니다.",
        }

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-flash-latest")

    image_bytes = image_file.getvalue()
    image_part = {
        "mime_type": image_file.type or "image/jpeg",
        "data": image_bytes,
    }

    prompt = (
        f"당신은 이미지의 진위 여부를 판별하는 디지털 포렌식 전문가이자, "
        f"자기계발 습관을 응원하는 관대한 심판관입니다.\n"
        f"오늘 날짜는 {today_date}입니다.\n"
        "사진에서 직접적인 행동(운동하는 모습, 책 읽는 모습)이 보이지 않아도 됩니다.\n"
        "정황 증거(Context)가 있다면 무조건 승인하세요. "
        "(예: 헬스장 자물쇠, 운동화, 도서관 책상, 노트북 화면, 타임스탬프가 찍힌 책상 등)\n"
        "날짜 검증 규칙: 사진 안에 날짜 텍스트(예: 2026/02/06)가 보일 경우, 오늘 날짜와 비교하세요. "
        "날짜가 보이는데 오늘과 다르면 무조건 '반려(촬영 날짜 불일치)' 처리하세요.\n"
        "날짜 텍스트의 자연스러움도 확인하세요. 종이나 물체의 곡면, 조명, 그림자와 자연스럽게 어우러지는지 보세요.\n"
        "디지털 편집 흔적을 검사하세요. 날짜 부분만 폰트가 유난히 선명하거나, 배경과 색감이 따로 놀거나, "
        "픽셀이 깨져 보이는 등 합성이나 조작이 의심되면 반드시 반려하세요.\n"
        "합성이나 조작의 흔적이 보이면 verified를 false로 설정하고, "
        "reason에 반드시 '이미지 조작이 의심됩니다'라는 문구를 포함해 주세요.\n"
        "거절은 오직 '관련 없는 사진(음식, 연예인, 풍경)'이거나, 위와 같은 조작/날짜 불일치가 의심될 때만 하세요.\n"
        "위 기준에 따라 이 사진이 자기계발과 관련된 인증샷인지 판단해 주세요. "
        '결과는 JSON 형식으로 {"verified": true 또는 false, "reason": "판단 이유"} 만 출력해.'
    )

    try:
        response = model.generate_content([prompt, image_part])
        text = (response.text or "").strip()

        # ```json 코드블록으로 감싸져 올 수 있으므로 제거
        if text.startswith("```"):
            # 첫 줄( ``` 또는 ```json ) 제거
            text = text.split("\n", 1)[1]
            # 마지막 ``` 제거
            if text.strip().endswith("```"):
                text = text.rsplit("```", 1)[0].strip()

        import json

        data = json.loads(text)
        verified = bool(data.get("verified"))
        reason = data.get("reason") or "AI가 별도의 이유를 제공하지 않았습니다."
        return {"verified": verified, "reason": reason}
    except Exception as e:
        return {
            "verified": False,
            "reason": f"AI 응답을 해석하는 중 오류가 발생했습니다: {e}",
        }


def load_data():
    """data.csv를 불러와 날짜 기준으로 정렬합니다."""
    df = pd.read_csv("data.csv")
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values("Date")


df = load_data()

# 최신 데이터 추출
latest = df.iloc[-1]
current_price = latest["Price"]
price_change = latest["Change"]

current_price_display = f"{current_price:,.0f} KRW"
price_change_display = f"{price_change:+,.0f} KRW"

# 제목
st.title("Me, Inc. (나 주식회사)")
st.caption("당신의 습관이 주가가 됩니다.")

# 헤더 영역 - 현재 주가 메트릭
st.markdown("### 오늘의 주가")
header_left, header_center, header_right = st.columns([1, 2, 1])
with header_center:
    st.metric(
        label="현재 주가",
        value=current_price_display,
        delta=price_change_display,
    )

st.markdown("---")

# 사이드바
with st.sidebar:
    st.header("자산 현황")
    st.metric(
        label="현재 주가",
        value=current_price_display,
        delta=price_change_display,
    )

# 차트 영역 - 날짜별 주가 변화
st.markdown("### 주가 차트")
fig = px.line(
    df,
    x="Date",
    y="Price",
    markers=True,
    title="날짜별 주가 변화",
    color_discrete_sequence=["red"],
)
fig.update_layout(
    xaxis_title="날짜",
    yaxis_title="주가 (KRW)",
    margin=dict(l=20, r=20, t=60, b=20),
)
st.plotly_chart(fig, use_container_width=True)

# 매수(인증) 영역 - 습관 인증 업로더
st.markdown("### 매수(습관 인증)")

# 업로드 처리 여부와 마지막 성공 파일명을 세션 상태로 관리 (무한 rerun/재탕 방지)
if "upload_processed" not in st.session_state:
    st.session_state.upload_processed = False
if "last_uploaded_filename" not in st.session_state:
    st.session_state.last_uploaded_filename = None

with st.expander("📷 습관 인증하고 주가 올리기", expanded=False):
    st.write("하루 습관을 인증하면 나의 주가가 올라갑니다.")
    uploaded_file = st.file_uploader(
        "인증 사진 업로드하기 (JPG, PNG)", type=["png", "jpg", "jpeg"]
    )

    # 인증 성공 시: AI 검증 → 주가 5% 인상 / 실패 시 반려
    if uploaded_file is not None and not st.session_state.upload_processed:
        filename = uploaded_file.name

        # 방금 성공한 사진과 동일한 파일명인 경우 재사용 방지
        if st.session_state.last_uploaded_filename == filename:
            st.warning("방금 인증한 사진입니다!")
        else:
            st.write("AI 심판관이 인증샷을 검토하고 있습니다...")
            today_str = datetime.date.today().isoformat()
            result = verify_image(uploaded_file, today_str)

            if result.get("verified"):
                # 인증 성공: AI 멘트를 세션에 저장하고, rerun 이후 맨 위에서 표시
                st.session_state["success_message"] = result.get("reason")

                # 가격 계산: 마지막 주가 기준 5% 인상 (정수)
                last_price = int(current_price)
                new_price = int(round(last_price * 1.05))
                delta = new_price - last_price

                # data.csv에 한 줄 추가 저장
                base_df = pd.read_csv("data.csv")
                new_row = pd.DataFrame(
                    [{"Date": today_str, "Price": new_price, "Change": delta}]
                )
                updated_df = pd.concat([base_df, new_row], ignore_index=True)
                updated_df.to_csv("data.csv", index=False)

                # 마지막 성공한 파일명을 기록
                st.session_state.last_uploaded_filename = filename

                # 처리 완료 표시 및 화면 갱신
                st.session_state.upload_processed = True
                st.rerun()
            else:
                # 반려된 경우: 주가 변경 없이 사유만 표시
                reason = result.get("reason") or "자기계발 인증샷으로 보기 어렵다고 판단되었습니다."
                st.error(f"반려되었습니다: {reason}")
                st.image(uploaded_file, caption="제출한 이미지", use_container_width=True)
                st.session_state.upload_processed = True

    # 업로드가 해제되면 다시 처리 가능하도록 플래그 초기화
    if uploaded_file is None and st.session_state.upload_processed:
        st.session_state.upload_processed = False
