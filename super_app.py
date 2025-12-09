import streamlit as st
import google.generativeai as genai
from openai import OpenAI
import anthropic
import requests
import pandas as pd
from PIL import Image
import io
import base64
import time

# --- 🛠️ 도구 상자 ---
def encode_image(image):
    buffered = io.BytesIO()
    image.save(buffered, format="JPEG")
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

# --- 1. 화면 설정 ---
st.set_page_config(page_title="AI 통합 솔루션", page_icon="🔮", layout="wide")

# --- 2. 사이드바 ---
with st.sidebar:
    st.header("🎮 컨트롤 타워")
    app_mode = st.selectbox("어떤 작업을 할까요?", ["📝 감성 작가 (고객 케어)", "📸 인스타 마케터 (비전 AI)"])
    st.divider()
    ai_provider = st.selectbox("어떤 AI를 고용할까요?", ["Gemini (Google)", "ChatGPT (OpenAI)", "Claude (Anthropic)", "Clova X (Naver)"])
    api_key = st.text_input(f"{ai_provider} API 키를 입력하세요", type="password")
    st.info("💡 키는 저장되지 않습니다.")

# --- 3. AI 엔진 (고객님 요청대로 2.5 버전 적용!) ---
def get_ai_response(provider, system_role, user_prompt, image=None):
    try:
        # 🟢 Gemini: 고객님이 원하시는 2.5 버전 사용
        if provider == "Gemini (Google)":
            genai.configure(api_key=api_key)
            
            # 👇 절대 1.5로 바꾸지 않겠습니다. 2.5로 고정합니다.
            model = genai.GenerativeModel('gemini-2.5-flash') 
            
            if image:
                return model.generate_content([user_prompt, image]).text
            else:
                return model.generate_content(f"{system_role}\n{user_prompt}").text

        # 🟢 ChatGPT
        elif provider == "ChatGPT (OpenAI)":
            client = OpenAI(api_key=api_key)
            if image:
                base64_image = encode_image(image)
                response = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {"role": "system", "content": system_role},
                        {"role": "user", "content": [
                            {"type": "text", "text": user_prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                        ]}
                    ]
                )
            else:
                response = client.chat.completions.create(model="gpt-4o", messages=[{"role": "system", "content": system_role}, {"role": "user", "content": user_prompt}])
            return response.choices[0].message.content

        # 🟢 Claude
        elif provider == "Claude (Anthropic)":
            client = anthropic.Anthropic(api_key=api_key)
            if image:
                base64_image = encode_image(image)
                message = client.messages.create(
                    model="claude-3-5-sonnet-20240620", max_tokens=1000,
                    messages=[{"role": "user", "content": [{"type": "image", "source": {"type": "base64", "media_type": "image/jpeg", "data": base64_image}}, {"type": "text", "text": user_prompt}]}]
                )
            else:
                message = client.messages.create(model="claude-3-5-sonnet-20240620", max_tokens=1000, system=system_role, messages=[{"role": "user", "content": user_prompt}])
            return message.content[0].text

        elif provider == "Clova X (Naver)":
            return "⚠️ 클로바X는 데모에서 지원하지 않습니다."

    except Exception as e:
        return f"🚨 에러 발생: {str(e)}"

# --- 4. 메인 화면 ---
if app_mode == "📝 감성 작가 (고객 케어)":
    st.title("🍊 AI 감성 작가 에이전트")
    uploaded_file = st.file_uploader("고객 명단(CSV)을 올려주세요", type=['csv'])
    
    if uploaded_file and st.button("메시지 생성 시작! 🚀"):
        if not api_key:
            st.warning("API 키를 입력해주세요!")
        else:
            df = pd.read_csv(uploaded_file)
            result_data = []
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            for index, row in df.iterrows():
                name = row.get('이름', '고객')
                issue = row.get('불만사항', '문의')
                solution = row.get('해결책', '상담')
                
                status_text.text(f"⏳ {name}님 ({index+1}/{len(df)}) 처리 중... (과부하 방지를 위해 천천히 진행됩니다)")
                
                # AI 요청
                response_text = get_ai_response(ai_provider, "친절한 상담원", f"고객:{name}, 불만:{issue}, 해결:{solution}. 사과 문자 3문장 작성.")
                
                result_data.append({"이름": name, "AI_메시지": response_text})
                progress_bar.progress((index + 1) / len(df))
                
                # 👇 [중요] 2.5 버전은 사용량이 적어서 10초는 쉬어야 안전합니다.
                time.sleep(10)
            
            status_text.success("작업 완료!")
            result_df = pd.DataFrame(result_data)
            st.dataframe(result_df)
            st.download_button("📥 엑셀 다운로드", result_df.to_csv(index=False).encode('utf-8-sig'), "result.csv", "text/csv")

elif app_mode == "📸 인스타 마케터 (비전 AI)":
    st.title("📸 인스타 감성 마케터")
    uploaded_file = st.file_uploader("사진 업로드", type=['jpg', 'png', 'jpeg'])
    
    if uploaded_file and st.button("인스타 멘트 작성! ✨"):
        if not api_key:
            st.warning("API 키를 입력해주세요!")
        else:
            image = Image.open(uploaded_file)
            st.image(image, caption='업로드된 사진', use_container_width=True)
            with st.spinner("분석 중..."):
                response_text = get_ai_response(ai_provider, "인스타 인플루언서", "이 사진에 어울리는 감성 멘트와 해시태그 10개 작성.", image)
                st.success("완료!")
                st.markdown(response_text)