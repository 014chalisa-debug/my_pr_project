import streamlit as st
import pypdf
import sqlite3
import os

# --- ตั้งค่าโฟลเดอร์เก็บไฟล์ PDF ที่สารบรรณแนบกลับมา ---
UPLOAD_DIR = "uploaded_pr_files"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

# --- ส่วนจัดการฐานข้อมูล (SQLite) ---
DB_NAME = "pr_database_v3.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_name TEXT,
            pdf_text_content TEXT,
            status TEXT,
            pr_number TEXT,
            final_pr_file TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

# เรียกใช้งานฐานข้อมูล
init_db()

# --- ตั้งค่าหน้าตาโปรแกรม ---
st.set_page_config(layout="wide")

# --- ตัวจัดการสถานะการล็อกอิน (Session State) ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "user_role" not in st.session_state:
    st.session_state.user_role = None
if "username" not in st.session_state:
    st.session_state.username = None

# =========================================================
# หน้าจอการล็อกอิน (Login Screen)
# =========================================================
if not st.session_state.logged_in:
    st.title("🔒 เข้าสู่ระบบ: Smart Document Numbering System")
    
    with st.form("login_form"):
        username_input = st.text_input("ชื่อผู้ใช้งาน (Username)")
        password_input = st.text_input("รหัสผ่าน (Password)", type="password")
        submit_button = st.form_submit_button("เข้าสู่ระบบ")
        
        if submit_button:
            # ตรวจสอบบัญชีเจ้าของงาน (User)
            if username_input == "user" and password_input == "1234":
                st.session_state.logged_in = True
                st.session_state.user_role = "User"
                st.session_state.username = "พนักงานทั่วไป"
                st.success("เข้าสู่ระบบสำเร็จ!")
                st.rerun()
            # ตรวจสอบบัญชีสารบรรณ (Admin)
            elif username_input == "admin" and password_input == "5678":
                st.session_state.logged_in = True
                st.session_state.user_role = "Admin"
                st.session_state.username = "เจ้าหน้าที่สารบรรณ"
                st.success("เข้าสู่ระบบสำเร็จ!")
                st.rerun()
            else:
                st.error("❌ ชื่อผู้ใช้งานหรือรหัสผ่านไม่ถูกต้อง")

# =========================================================
# หน้าจอหลักหลังล็อกอินสำเร็จ (Main Application)
# =========================================================
else:
    # แถบเมนูด้านข้างแสดงโปรไฟล์และปุ่มออกจากระบบ
    st.sidebar.title("👤 โปรไฟล์ผู้ใช้งาน")
    st.sidebar.write(f"**ชื่อ:** {st.session_state.username}")
    st.sidebar.write(f"**สิทธิ์:** {st.session_state.user_role}")
    
    if st.sidebar.button("🚪 ออกจากระบบ"):
        st.session_state.logged_in = False
        st.session_state.user_role = None
        st.session_state.username = None
        st.rerun()

    # -----------------------------------------------------
    # สิทธิ์ของพนักงาน (User View)
    # -----------------------------------------------------
    if st.session_state.user_role == "User":
        st.title("📌 ระบบส่งตรวจเอกสารใบเสนอราคา")
        st.subheader(f"สวัสดีครับคุณ {st.session_state.username} 👋")
        
        owner_name = st.text_input("ระบุชื่อผู้ส่งเอกสารอีกครั้งเพื่อบันทึกข้อมูล", value=st.session_state.username)
        uploaded_file = st.file_uploader("กรุณาเลือกไฟล์ PDF ใบเสนอราคา", type=["pdf"])

        if st.button("ส่งเอกสารเข้าตรวจและขอเลข PR") and uploaded_file is not None and owner_name:
            pdf_reader = pypdf.PdfReader(uploaded_file)
            text_content = ""
            for page in pdf_reader.pages:
                text_content += page.extract_text()
                
            conn = sqlite3.connect(DB_NAME)
            cursor = conn.cursor()
            cursor.execute("SELECT owner_name FROM documents WHERE pdf_text_content = ?", (text_content,))
            duplicate = cursor.fetchone()
            
            if duplicate:
                st.error(f"❌ ตรวจพบความซ้ำซ้อน! เอกสารใบเสนอราคานี้เคยถูกส่งเข้าระบบไปแล้วโดยคุณ {duplicate[0]}")
            else:
                cursor.execute('''
                    INSERT INTO documents (owner_name, pdf_text_content, status, pr_number, final_pr_file)
                    VALUES (?, ?, ?, ?, ?)
                ''', (owner_name, text_content, "รอดำเนินการ", "ยังไม่ออกเลข", ""))
                conn.commit()
                st.success("✅ ตรวจสอบผ่าน! เอกสารไม่ซ้ำซ้อน ระบบได้ส่งเรื่องให้ฝั่งสารบรรณพิจารณาแล้ว")
            conn.close()
            
        st.write("---")
        st.write("🔍 **ติดตามสถานะ ค้นหาเลข PR และดาวน์โหลดเอกสารของคุณ**")
        search_query = st.text_input("พิมพ์ชื่อเพื่อค้นหาประวัติการส่ง")
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        if search_query:
            cursor.execute("SELECT id, owner_name, status, pr_number, created_at, final_pr_file FROM documents WHERE owner_name LIKE ?", (f"%{search_query}%",))
        else:
            cursor.execute("SELECT id, owner_name, status, pr_number, created_at, final_pr_file FROM documents")
            
        rows = cursor.fetchall()
        conn.close()
        
        if rows:
            for row in rows:
                with st.container(border=True):
                    st.write(f"📄 ไอดีเอกสาร: {row[0]} | ผู้ส่ง: {row[1]} | ⏰ วันที่ส่ง: {row[4]}")
                    st.write(f"**สถานะปัจจุบัน:** `{row[2]}` | **เลข PR:** `{row[3]}`")
                    
                    if row[5]:
                        file_path = os.path.join(UPLOAD_DIR, row[5])
                        if os.path.exists(file_path):
                            with open(file_path, "rb") as f:
                                st.download_button(
                                    label="📥 ดาวน์โหลดไฟล์ PR ที่ออกเลขแล้ว",
                                    data=f,
                                    file_name=row[5],
                                    mime="application/pdf",
                                    key=f"dl_{row[0]}"
                                )
                    elif row[2] == "อนุมัติและออกเลขแล้ว":
                        st.caption("⏳ สารบรรณกำลังจัดเตรียมไฟล์เอกสาร...")
        else:
            st.caption("ยังไม่มีข้อมูลการส่งเอกสารในระบบ")

    # -----------------------------------------------------
    # สิทธิ์ของสารบรรณ (Admin View)
    # -----------------------------------------------------
    elif st.session_state.user_role == "Admin":
        st.title("💼 ระบบจัดการและออกเลขที่เอกสาร")
        st.subheader("แดชบอร์ดผู้ดูแลระบบสารบรรณ")
        
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT id, owner_name, status, pr_number, created_at, final_pr_file FROM documents")
        all_docs = cursor.fetchall()
        
        st.write(f"📋 มีเอกสารในระบบทั้งหมด: {len(all_docs)} รายการ")
        
        if all_docs:
            for doc in all_docs:
                with st.expander(f"📦 เรื่องจากคุณ {doc[1]} | สถานะปัจจุบัน: {doc[2]} (ส่งเมื่อ: {doc[4]})"):
                    st.write(f"**ไอดีเอกสาร:** {doc[0]}")
                    
                    status_options = ["รอดำเนินการ", "อนุมัติและออกเลขแล้ว", "ปฏิเสธเนื่องจากเอกสารซ้ำ"]
                    current_idx = status_options.index(doc[2]) if doc[2] in status_options else 0
                    new_status = st.selectbox("เปลี่ยนสถานะเอกสาร", status_options, index=current_idx, key=f"status_{doc[0]}")
                    
                    default_pr = doc[3] if doc[3] != "ยังไม่ออกเลข" else f"PR-2026-{doc[0]:04d}"
                    pr_num_input = st.text_input("ระบุเลข PR", value=default_pr, key=f"pr_{doc[0]}")
                    
                    st.write("📎 **แนบไฟล์เอกสาร PR ที่มีเลขแล้ว (PDF เท่านั้น)**")
                    if doc[5]:
                        st.success(f"📎 ไฟล์ปัจจุบันในระบบ: {doc[5]}")
                    admin_file = st.file_uploader("อัปโหลดไฟล์ PR ฉบับสมบูรณ์", type=["pdf"], key=f"file_admin_{doc[0]}")
                    
                    if st.button("บันทึกการอัปเดตข้อมูล", key=f"btn_{doc[0]}"):
                        filename = doc[5]
                        if admin_file is not None:
                            filename = f"PR_DONE_{doc[0]}_{admin_file.name}"
                            saved_path = os.path.join(UPLOAD_DIR, filename)
                            with open(saved_path, "wb") as f:
                                f.write(admin_file.getbuffer())
                        
                        cursor.execute('''
                            UPDATE documents 
                            SET status = ?, pr_number = ?, final_pr_file = ?
                            WHERE id = ?
                        ''', (new_status, pr_num_input if new_status == "อนุมัติและออกเลขแล้ว" else "ไม่อนุมัติ", filename, doc[0]))
                        conn.commit()
                        st.success("บันทึกข้อมูลและอัปเดตไฟล์เรียบร้อยแล้ว!")
                        st.rerun()
        conn.close()
