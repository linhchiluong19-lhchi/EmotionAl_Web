import streamlit as st
import cv2
from deepface import DeepFace
from PIL import Image
import numpy as np
import sqlite3

# 1. Khởi tạo Database
def init_db():
    conn = sqlite3.connect('emotion_app.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (username TEXT PRIMARY KEY, password TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS history (username TEXT, emotion TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

init_db()

# 2. Quản lý trạng thái Đăng nhập
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False

if not st.session_state.logged_in:
    st.sidebar.title("🔐 Hệ thống AI")
    menu = ["Đăng nhập", "Đăng ký"]
    choice = st.sidebar.selectbox("Lựa chọn", menu)
    
    username = st.sidebar.text_input("Tên đăng nhập")
    password = st.sidebar.text_input("Mật khẩu", type='password')

    if choice == "Đăng ký":
        if st.sidebar.button("Tạo tài khoản"):
            conn = sqlite3.connect('emotion_app.db')
            c = conn.cursor()
            try:
                c.execute("INSERT INTO users VALUES (?,?)", (username, password))
                conn.commit()
                st.sidebar.success("Đã tạo xong! Giờ hãy Đăng nhập nhé.")
            except:
                st.sidebar.error("Tên này có người dùng rồi Chi ạ!")
            conn.close()
            
    elif choice == "Đăng nhập":
        if st.sidebar.button("Vào hệ thống"):
            conn = sqlite3.connect('emotion_app.db')
            c = conn.cursor()
            c.execute("SELECT * FROM users WHERE username=? AND password=?", (username, password))
            if c.fetchone():
                st.session_state.logged_in = True
                st.session_state.user = username
                st.rerun()
            else:
                st.sidebar.error("Sai mật khẩu hoặc tài khoản rồi Chi!")
            conn.close()
    
    st.stop() # Dừng lại nếu chưa đăng nhập

# 3. Giao diện chính sau khi Đăng nhập
st.set_page_config(page_title="AI Emotion Detection", layout="centered")
st.title("😊 Hệ thống Nhận diện Cảm xúc AI")
st.sidebar.write(f"👤 Tài khoản: **{st.session_state.user}**")

if st.sidebar.button("Đăng xuất"):
    st.session_state.logged_in = False
    st.rerun()

img_file_buffer = st.camera_input("Chi hãy nhìn vào camera để quét mặt nhé")

if img_file_buffer is not None:
    bytes_data = img_file_buffer.getvalue()
    cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)

    try:
    # 1. Chạy AI phân tích (Thay cho dòng 75 cũ)
        results = DeepFace.analyze(cv2_img, actions=['emotion'], enforce_detection=False)
        
        # Lấy bảng điểm chi tiết của tất cả cảm xúc
        all_emotions = results[0]['emotion']
        main_emotion = results[0]['dominant_emotion']
        
        # 2. Hiển thị biểu đồ để Chi theo dõi độ nhạy
        st.write("📊 **Phân tích chi tiết độ nhạy cảm xúc:**")
        import pandas as pd
        df_emotions = pd.DataFrame(list(all_emotions.items()), columns=['Cảm xúc', 'Độ tin cậy (%)'])
        st.bar_chart(df_emotions.set_index('Cảm xúc'))

        # 3. Lưu vào lịch sử
        conn = sqlite3.connect('emotion_app.db')
        c = conn.cursor()
        c.execute("INSERT INTO history (username, emotion) VALUES (?,?)", (st.session_state.user, main_emotion))
        conn.commit()
        conn.close()

        # 4. Dịch cảm xúc sang Tiếng Việt
        emotion_vn = {
            'angry': 'Tức giận 😡', 'disgust': 'Ghê tởm 🤢', 'fear': 'Sợ hãi 😨',
            'happy': 'Hạnh phúc 😄', 'sad': 'Buồn bã 😢', 'surprise': 'Ngạc nhiên 😲', 'neutral': 'Bình thường 😐'
        }
        st.success(f"Kết quả chính: **{emotion_vn.get(main_emotion, main_emotion)}**")

        # 5. Gợi ý thông minh (Đã chỉnh cho nhạy hơn)
        st.markdown("---")
        st.subheader("💡 Gợi ý dành cho Chi")
        
        # Nếu AI thấy độ buồn (sad) > 20% hoặc độ ngạc nhiên (surprise) > 20%
        if all_emotions['sad'] > 20 or main_emotion == 'sad':
            st.warning("🎵 AI thấy Chi hơi buồn một chút. Nghe nhạc cho vui lên nhé!")
            st.video("https://www.youtube.com/watch?v=lFcSrYw-ARY")
        elif all_emotions['surprise'] > 20 or main_emotion == 'surprise':
            st.info("😲 Chi đang hốt hoảng à? Hít thở sâu và thư giãn nhé!")
        elif main_emotion == 'happy':
            st.balloons()
            st.success("Tâm trạng tuyệt vời! Học AI tiếp thôi Chi ơi.")
            
    except Exception as e:
        st.error("Không quét được mặt, Chi thử lại nhé!")

# 5. Xem lịch sử (Tùy chọn thêm)
if st.checkbox("Xem lịch sử cảm xúc của tôi"):
    conn = sqlite3.connect('emotion_app.db')     
    import pandas as pd
    df = pd.read_sql_query(f"SELECT emotion, timestamp FROM history WHERE username='{st.session_state.user}'", conn)
    st.dataframe(df.tail(10))
    conn.close()  
     