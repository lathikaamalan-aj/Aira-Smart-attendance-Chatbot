import re
from datetime import datetime, timedelta, timezone

import psycopg2
import streamlit as st

IST = timezone(timedelta(hours=5, minutes=30))
YEARS = {"1st year": "I", "2nd year": "II", "3rd year": "III", "4th year": "IV",
         "1st": "I", "2nd": "II", "3rd": "III", "4th": "IV", "1": "I", "2": "II", "3": "III", "4": "IV"}


def query(sql, params):
    conn = psycopg2.connect(st.secrets["DATABASE_URL"])
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchall()
    finally:
        conn.close()


def login_box():
    with st.sidebar:
        if st.session_state.get("student"):
            st.success(f"Logged in: {st.session_state.student}")
            if st.button("Logout"):
                for k in ("student", "messages", "chat"):
                    st.session_state.pop(k, None)
                st.rerun()
            return
        user = st.text_input("Register number")
        pw = st.text_input("Password", type="password")
        if st.button("Student login"):
            if query("SELECT 1 FROM users WHERE username=%s AND password=%s AND role='student'",
                     (user.strip(), pw)):
                st.session_state.student = user.strip()
                st.rerun()
            st.error("Invalid register number or password.")


def my_answer(q):
    """Returns an answer for personal questions, or None so Gemini handles it."""
    text = q.lower()
    words = set(re.findall(r"[a-z]+", text))
    mine = bool(words & {"my", "i", "me", "en", "ennoda", "enaku", "enakku", "naan", "na"})
    wants_attendance = mine and any(w in text for w in ("attendance", "percent", "present", "absent", "hour"))
    wants_class = bool(words & {"today", "innaiku", "inniku", "innaikku"}) and any(
        w in text for w in ("class", "timetable", "period", "subject"))
    if not (wants_attendance or wants_class):
        return None

    sid = st.session_state.get("student")
    if not sid:
        return "Unga details paarkka, sidebar-la register number and password pottu login pannunga."

    if wants_attendance:
        rows = query("SELECT LOWER(TRIM(status)) FROM attendance WHERE student_id=%s", (sid,))
        present = sum(r[0] == "present" for r in rows)
        absent = sum(r[0] == "absent" for r in rows)
        total = present + absent
        if not total:
            return "Innum attendance mark aagala."
        return (f"Mark aana {total} hours-la {present} hours present, {absent} hours absent.\n"
                f"Attendance percentage: {present * 100 / total:.1f}%")

    info = query("SELECT year, department FROM students WHERE student_id=%s", (sid,))
    if not info:
        return "Unga student record kedaikkala."
    year, dept = info[0]
    year = str(year or "").strip()
    year = YEARS.get(year.lower(), year)
    day = datetime.now(IST).strftime("%A")
    rows = query("""SELECT time, subject, faculty FROM timetable
                    WHERE UPPER(TRIM(year))=UPPER(%s) AND LOWER(TRIM(department))=LOWER(TRIM(%s))
                    AND LOWER(TRIM(day))=LOWER(%s)""", (year, str(dept or ""), day))
    if not rows:
        return f"Innaiku ({day}) timetable-la class illa."

    def start(r):
        m = re.search(r"(\d{1,2})[:.](\d{2})", str(r[0]))
        if not m:
            return 9999
        h = int(m[1])
        return (h + 12 if h < 8 else h) * 60 + int(m[2])

    return f"Innaiku ({day}) class:\n" + "\n".join(
        f"- {t} : {s} ({f or '-'})" for t, s, f in sorted(rows, key=start))
