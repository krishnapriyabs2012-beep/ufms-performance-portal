import datetime as dt
import random
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="UFMS Performance Portal", layout="wide")

# KRA, KPI, weight, threshold, target, stretch, source, frequency (proposed values: confirm with UFMS)
DEPTS = {
    "Facility": {
        "okr": "Be the most reliable FM partner. KR: SLA 95%; audit 90; repeat findings -30%",
        "var": 10,
        "kpis": [
            ("Asset upkeep", "Preventive maintenance on time %", 30, 95, 98, 100, "CAFM", "Weekly"),
            ("Service delivery", "Tickets closed within SLA %", 30, 90, 93, 97, "Ticketing", "Weekly"),
            ("Site quality", "Site audit score", 25, 85, 90, 95, "Audit", "Monthly"),
            ("Cost control", "Consumables within budget %", 15, 95, 97, 99, "ERP", "Monthly"),
        ],
    },
    "Security": {
        "okr": "Zero unguarded critical posts. KR: coverage 100%; incident logs 100%; drills 100%",
        "var": 10,
        "kpis": [
            ("Deployment", "Critical shift coverage %", 40, 98, 100, 100, "Attendance app", "Daily"),
            ("Incident control", "Incidents logged within SLA %", 25, 95, 100, 100, "Incident log", "Weekly"),
            ("Response", "Responses within 10 min %", 20, 90, 95, 99, "Incident log", "Weekly"),
            ("Vigilance", "Scheduled patrols completed %", 15, 90, 95, 99, "Patrol log", "Daily"),
        ],
    },
    "HR & Admin": {
        "okr": "Build a stable, compliant workforce. KR: filings 100%; hiring TAT 15 days; attrition down",
        "var": 8,
        "kpis": [
            ("Compliance", "On-time payroll and filings %", 35, 98, 100, 100, "Payroll", "Monthly"),
            ("Hiring", "Roles filled within 20 days %", 25, 75, 85, 95, "HRMS", "Monthly"),
            ("Data accuracy", "Attendance/onboarding accuracy %", 25, 96, 98, 100, "HRMS audit", "Monthly"),
            ("Employee service", "Requests closed within 48 h %", 15, 85, 92, 98, "Helpdesk", "Weekly"),
        ],
    },
    "Branch Leadership": {
        "okr": "Grow profitably. KR: retention 95%; SLA 95%; zero major escalations",
        "var": 15,
        "kpis": [
            ("Clients", "Client retention %", 30, 90, 95, 100, "CRM", "Half-yearly"),
            ("Operations", "Branch SLA adherence %", 30, 92, 95, 98, "SLA report", "Monthly"),
            ("Finance", "Budget adherence %", 20, 95, 97, 100, "Finance", "Monthly"),
            ("Compliance", "Statutory audit compliance %", 20, 98, 100, 100, "Audit", "Quarterly"),
        ],
    },
}

SCALE = {
    1: "Unsatisfactory: misses threshold, repeated lapses",
    2: "Needs improvement: some thresholds missed",
    3: "Meets: delivers targets, follows SOPs",
    4: "Exceeds: above target, prevents problems",
    5: "Outstanding: stretch results, develops others",
}

COMP = {
    "Compliance & integrity": ("Keeps accurate logs; follows SOPs", "Audits the team; never overlooks falsification"),
    "Client handling": ("Polite, escalates on time", "De-escalates and retains clients"),
    "Ownership": ("Punctual, closes own tasks", "Anticipates shortages, plans cover"),
}

FUNC = {
    "Facility": "Technical upkeep (HVAC, electrical, plumbing)",
    "Security": "Post orders and emergency response",
    "HR & Admin": "Labour law and payroll",
    "Branch Leadership": "P&L and contract management",
}

DESIGNATIONS = {
    "Facility": ["Facility Executive", "FM Technician", "Site Supervisor", "Facility Manager"],
    "Security": ["Security Guard", "Shift Supervisor", "Security Officer", "Security Manager"],
    "HR & Admin": ["HR Executive", "Admin Coordinator", "Talent Specialist", "HR & Admin Manager"],
    "Branch Leadership": ["Operations Lead", "Assistant Branch Manager", "Branch Manager"],
}

BANDS = pd.DataFrame(
    [
        ("G1", "Executive", 216000, 270000, 324000),
        ("G2", "Field Officer", 288000, 360000, 432000),
        ("G3", "Manager", 540000, 720000, 900000),
        ("G4", "Branch Manager", 840000, 1100000, 1360000),
    ],
    columns=["Grade", "Role", "Min", "Mid", "Max"],
)

MERIT = pd.DataFrame(
    [[0, 0, 0], [3, 2, 0], [8, 6, 4], [11, 9, 7], [14, 12, 9]],
    index=[1, 2, 3, 4, 5],
    columns=["Below 90%", "90-110%", "Above 110%"],
)


def init_state():
    if "employees" not in st.session_state:
        r = random.Random(7)
        depts = ["Facility", "Security", "HR & Admin"]
        statuses = ["Completed", "Submitted", "Pending"]
        rows = []
        for i in range(24):
            d = depts[i % 3]
            m = f"{d} Mgr {'A' if i % 2 else 'B'}"
            w = [1, 2, 6, 8, 5] if m == "Security Mgr A" else [0, 1, 8, 1, 0] if m == "HR & Admin Mgr B" else [1, 3, 8, 5, 2]
            rating = r.choices([1, 2, 3, 4, 5], w)[0]
            h1 = round(max(1.0, min(5.0, rating + r.choice([-0.4, -0.2, 0.0, 0.2]))), 2)
            h2 = round(max(1.0, min(5.0, rating + r.choice([-0.2, 0.0, 0.2, 0.3]))), 2)
            kpi_ach = round(min(130.0, max(65.0, rating * 20 + r.uniform(-5, 8))), 1)
            rows.append(
                {
                    "ID": f"EMP{i + 1:03d}",
                    "Name": f"Employee {i + 1:02d}",
                    "Department": d,
                    "Designation": DESIGNATIONS[d][i % len(DESIGNATIONS[d])],
                    "Manager": m,
                    "Site": r.choice(["Standard", "Complex 24x7"]),
                    "Rating": rating,
                    "KPI_Achievement_Pct": kpi_ach,
                    "Review_Status": statuses[i % 3],
                    "H1_2025": h1,
                    "H2_2025": h2,
                    "Current_Score": float(rating),
                    "Competency_Gap": "Client handling" if rating <= 2 else ("Ownership" if rating == 3 else "Compliance & integrity"),
                }
            )
        st.session_state.employees = pd.DataFrame(rows)

    st.session_state.setdefault("ai_provider", "Gemini")
    st.session_state.setdefault("ai_api_key", "")
    st.session_state.setdefault("ai_model", "gemini-2.5-flash")
    st.session_state.setdefault("log", [])


def people() -> pd.DataFrame:
    return st.session_state.employees


def ai(task: str, text: str, fallback: str) -> str:
    provider = st.session_state.get("ai_provider", "Gemini")
    key = st.session_state.get("ai_api_key", "").strip()
    if not key:
        try:
            key = st.secrets.get("GEMINI_API_KEY" if provider == "Gemini" else "OPENAI_API_KEY", "").strip()
        except Exception:
            key = ""

    model = st.session_state.get("ai_model", "").strip()
    if key:
        try:
            if provider == "Gemini":
                gem_model = model or "gemini-2.5-flash"
                res = requests.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{gem_model}:generateContent",
                    headers={"x-goog-api-key": key},
                    timeout=30,
                    json={"contents": [{"parts": [{"text": f"{task}\n\n{text}"}]}]},
                )
                res.raise_for_status()
                out = res.json()["candidates"][0]["content"]["parts"][0]["text"]
                return f"Gemini ({gem_model}) draft:\n{out}"
            else:
                oai_model = model or "gpt-4o-mini"
                res = requests.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                    timeout=30,
                    json={
                        "model": oai_model,
                        "messages": [
                            {"role": "system", "content": "You are an HR performance and operations assistant for a facility management organization."},
                            {"role": "user", "content": f"{task}\n\n{text}"},
                        ],
                    },
                )
                res.raise_for_status()
                out = res.json()["choices"][0]["message"]["content"]
                return f"ChatGPT ({oai_model}) draft:\n{out}"
        except Exception as exc:
            st.warning(f"{provider} API call failed ({exc}); showing rule-based result.")
    return "Rule-based draft:\n" + fallback


def log(kind: str, data: str):
    st.session_state.setdefault("log", []).append(
        {"time": dt.datetime.now().strftime("%d-%m %H:%M"), "type": kind, "detail": data}
    )


def history(kind: str):
    rows = [x for x in st.session_state.get("log", []) if x["type"] == kind]
    if rows:
        st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def kpi_table(d: str):
    st.dataframe(
        pd.DataFrame(DEPTS[d]["kpis"], columns=["KRA", "KPI", "Weight", "Threshold", "Target", "Stretch", "Source", "Frequency"]),
        hide_index=True,
        use_container_width=True,
    )


def render_ai_settings_sidebar():
    with st.sidebar.expander("AI API Key Settings", expanded=False):
        provider = st.selectbox("AI Provider", ["Gemini", "ChatGPT (OpenAI)"], index=0 if st.session_state.ai_provider == "Gemini" else 1)
        st.session_state.ai_provider = "Gemini" if provider.startswith("Gemini") else "OpenAI"
        default_model = "gemini-2.5-flash" if st.session_state.ai_provider == "Gemini" else "gpt-4o-mini"
        st.session_state.ai_model = st.text_input("Model name", value=st.session_state.ai_model or default_model)
        entered_key = st.text_input(
            f"{provider} API Key",
            value=st.session_state.ai_api_key,
            type="password",
            help="Stored only in this browser session. Leave blank to use secrets.toml or rule-based fallback.",
        )
        st.session_state.ai_api_key = entered_key
        if st.session_state.ai_api_key:
            st.caption(f"Active session key set for {provider}.")
        else:
            st.caption("No session key set; checking secrets.toml or rule-based fallback.")


# ---------------- PAGES ----------------

def guide():
    st.header("How you are assessed")
    st.markdown(
        "**Strategy -> Company OKRs -> Department KRAs -> KPIs -> Your goals**\n\n"
        "**Final score** = 65% KPIs + 25% behaviours + 10% client/team feedback. OKRs guide stretch work and **do not affect pay**.\n\n"
        "**Calendar:** April goal setting · monthly check-in · quarterly review · October half-year review · March appraisal, then calibration and increments.\n\n"
        "**Method:** MBO for results plus behaviourally anchored ratings."
    )
    st.table(pd.DataFrame({"Meaning": SCALE.values()}, index=SCALE.keys()))


def employee_management(role: str, d: str):
    st.header("Employee Management & Synthetic Database")
    df = people().copy()

    col_f1, col_f2, col_f3 = st.columns(3)
    dept_filter = col_f1.selectbox("Filter Department", ["All"] + list(DEPTS))
    status_filter = col_f2.selectbox("Filter Review Status", ["All", "Pending", "Submitted", "Completed"])
    search_q = col_f3.text_input("Search by ID, Name, or Designation").strip().lower()

    view_df = df.copy()
    if dept_filter != "All":
        view_df = view_df[view_df["Department"] == dept_filter]
    if status_filter != "All":
        view_df = view_df[view_df["Review_Status"] == status_filter]
    if search_q:
        mask = (
            view_df["ID"].str.lower().str.contains(search_q, na=False)
            | view_df["Name"].str.lower().str.contains(search_q, na=False)
            | view_df["Designation"].str.lower().str.contains(search_q, na=False)
        )
        view_df = view_df[mask]

    st.subheader("Employee Database")
    st.dataframe(view_df, hide_index=True, use_container_width=True)

    c_reset, _ = st.columns([1, 4])
    if c_reset.button("Reset Synthetic Database"):
        del st.session_state["employees"]
        init_state()
        st.rerun()

    st.divider()
    tab_add, tab_edit = st.tabs(["Add New Employee", "Edit Existing Employee"])

    with tab_add:
        with st.form("add_emp_form"):
            a1, a2, a3 = st.columns(3)
            new_id = a1.text_input("Employee ID", value=f"EMP{len(df) + 1:03d}")
            new_name = a2.text_input("Full Name", placeholder="e.g., Aarav Nair")
            new_dept = a3.selectbox("Department", list(DEPTS), index=list(DEPTS).index(d))

            b1, b2, b3 = st.columns(3)
            new_desig = b1.selectbox("Designation", DESIGNATIONS[new_dept])
            new_mgr = b2.text_input("Reporting Manager", value=f"{new_dept} Mgr A")
            new_site = b3.selectbox("Site Type", ["Standard", "Complex 24x7"])

            c1, c2, c3 = st.columns(3)
            new_status = c1.selectbox("Review Status", ["Pending", "Submitted", "Completed"])
            new_rating = c2.slider("Initial Rating (1-5)", 1, 5, 3)
            new_gap = c3.selectbox("Primary Competency Gap", list(COMP))

            if st.form_submit_button("Add Employee"):
                if not new_id.strip() or not new_name.strip():
                    st.error("Employee ID and Name are required.")
                elif new_id.strip() in df["ID"].values:
                    st.error("An employee with this ID already exists.")
                else:
                    new_row = {
                        "ID": new_id.strip(),
                        "Name": new_name.strip(),
                        "Department": new_dept,
                        "Designation": new_desig,
                        "Manager": new_mgr.strip(),
                        "Site": new_site,
                        "Rating": new_rating,
                        "KPI_Achievement_Pct": float(new_rating * 20),
                        "Review_Status": new_status,
                        "H1_2025": float(new_rating),
                        "H2_2025": float(new_rating),
                        "Current_Score": float(new_rating),
                        "Competency_Gap": new_gap,
                    }
                    st.session_state.employees = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                    log("employee", f"Added {new_id.strip()} ({new_name.strip()}, {new_dept})")
                    st.success(f"Added {new_name.strip()} ({new_id.strip()}).")
                    st.rerun()

    with tab_edit:
        emp_ids = df["ID"].tolist()
        sel_id = st.selectbox("Select Employee to Edit", emp_ids)
        curr = df[df["ID"] == sel_id].iloc[0]

        with st.form("edit_emp_form"):
            e1, e2, e3 = st.columns(3)
            e_name = e1.text_input("Name", value=curr["Name"])
            e_dept = e2.selectbox("Department", list(DEPTS), index=list(DEPTS).index(curr["Department"]))
            desig_opts = DESIGNATIONS[e_dept]
            desig_idx = desig_opts.index(curr["Designation"]) if curr["Designation"] in desig_opts else 0
            e_desig = e3.selectbox("Designation", desig_opts, index=desig_idx)

            f1, f2, f3 = st.columns(3)
            e_mgr = f1.text_input("Reporting Manager", value=curr["Manager"])
            e_site = f2.selectbox("Site Type", ["Standard", "Complex 24x7"], index=0 if curr["Site"] == "Standard" else 1)
            e_status = f3.selectbox("Review Status", ["Pending", "Submitted", "Completed"], index=["Pending", "Submitted", "Completed"].index(curr["Review_Status"]))

            if st.form_submit_button("Save Changes"):
                idx = df.index[df["ID"] == sel_id][0]
                st.session_state.employees.loc[idx, ["Name", "Department", "Designation", "Manager", "Site", "Review_Status"]] = [
                    e_name.strip(),
                    e_dept,
                    e_desig,
                    e_mgr.strip(),
                    e_site,
                    e_status,
                ]
                log("employee", f"Updated {sel_id} ({e_name.strip()}) -> status {e_status}")
                st.success(f"Updated {sel_id}.")
                st.rerun()


def department(d: str):
    st.header(f"{d}: your scorecard")
    st.info("OKR: " + DEPTS[d]["okr"])
    kpi_table(d)
    st.subheader("Competencies")
    st.table(pd.DataFrame(COMP, index=["Executive / Field", "Manager"]).T)
    st.write("Functional: **" + FUNC[d] + "** (Executive/Field: applies it correctly; Manager: coaches others and improves SOPs)")


def goals_and_kpi_calc(d: str):
    st.header("Goals, Check-ins & Automatic KPI Calculation")

    df = people()
    dept_emps = df[df["Department"] == d]
    emp_choice = st.selectbox(
        "Select Employee for KPI Calculation",
        dept_emps["ID"].tolist() if not dept_emps.empty else df["ID"].tolist(),
    )

    st.subheader("Automatic KPI Achievement Calculator")
    st.caption("Enter actual performance values against each KPI's target. Achievement % is capped at 120% per KPI and weighted by department weights.")

    kpis = DEPTS[d]["kpis"]
    calc_rows = []
    weighted_ach = 0.0
    weighted_score_5 = 0.0

    for kra, kpi_name, weight, thresh, target, stretch, src, freq in kpis:
        actual = st.number_input(
            f"{kpi_name} (Target: {target}, Threshold: {thresh}, Weight: {weight}%)",
            min_value=0.0,
            max_value=200.0,
            value=float(target),
            step=1.0,
            key=f"kpi_act_{d}_{kpi_name}",
        )
        ach_pct = round(min(120.0, (actual / target) * 100.0), 1) if target else 0.0
        if actual < thresh:
            rating_pt = 1.5
        elif actual < target:
            rating_pt = round(2.0 + ((actual - thresh) / max(target - thresh, 1e-6)) * 1.0, 2)
        elif actual < stretch:
            rating_pt = round(3.0 + ((actual - target) / max(stretch - target, 1e-6)) * 1.0, 2)
        else:
            rating_pt = 5.0

        weighted_ach += ach_pct * (weight / 100.0)
        weighted_score_5 += rating_pt * (weight / 100.0)
        calc_rows.append(
            {
                "KRA": kra,
                "KPI": kpi_name,
                "Weight %": weight,
                "Actual": actual,
                "Target": target,
                "Achievement %": ach_pct,
                "KPI Rating (1-5)": rating_pt,
            }
        )

    weighted_ach = round(weighted_ach, 1)
    weighted_score_5 = round(weighted_score_5, 2)

    m1, m2 = st.columns(2)
    m1.metric("Overall KPI Achievement %", f"{weighted_ach}%")
    m2.metric("Weighted KPI Score (1-5)", f"{weighted_score_5} / 5.0")
    st.dataframe(pd.DataFrame(calc_rows), hide_index=True, use_container_width=True)

    if st.button("Apply Calculated KPI Score to Employee"):
        mask = st.session_state.employees["ID"] == emp_choice
        st.session_state.employees.loc[mask, "KPI_Achievement_Pct"] = weighted_ach
        st.session_state.employees.loc[mask, "Current_Score"] = weighted_score_5
        log("kpi_calc", f"{emp_choice} ({d}): KPI achievement {weighted_ach}%, score {weighted_score_5}")
        st.success(f"Updated {emp_choice} with KPI Achievement {weighted_ach}% and score {weighted_score_5}.")

    st.divider()
    st.subheader("Goals & Check-in Notes")
    g = st.text_input("Goal or check-in note")
    p = st.slider("Progress %", 0, 100, 0)
    if st.button("Save Check-in") and g:
        log("check-in", f"{d} ({emp_choice}): {g} ({p}%)")
    history("check-in")

    st.divider()
    st.subheader("AI Feature 1: AI KPI / OKR Generator")
    desig_in = st.text_input("Employee Designation", value="Site Supervisor")
    resp_in = st.text_area(
        "Job Responsibilities & Context",
        value="Oversee daily preventive maintenance, vendor SLA tracking, shift readiness, and client escalations.",
    )
    if st.button("Generate KPIs & OKR"):
        prompt_text = f"Department: {d}\nDesignation: {desig_in}\nResponsibilities: {resp_in}"
        fallback_txt = (
            f"1. OKR: Deliver reliable {d} operations for {desig_in} role.\n"
            f"2. KPI 1: Achieve >=96% on-time completion for core {d} tasks.\n"
            f"3. KPI 2: Reduce repeat {d} escalations by 25% over the quarter.\n"
            f"4. KPI 3: Maintain 100% timely documentation and audit readiness."
        )
        st.session_state.generated_okr = ai(
            "Suggest 1 clear OKR and 3 measurable SMART KPIs tailored to this employee's department, designation, and job responsibilities.",
            prompt_text,
            fallback_txt,
        )
    if "generated_okr" in st.session_state:
        edited_okr = st.text_area("Review / Edit Generated KPIs & OKR", st.session_state.generated_okr, height=150)
        if st.button("Approve & Log KPI/OKR"):
            log("check-in", f"{emp_choice} OKR/KPIs: {edited_okr[:240]}")
            st.success("Approved and logged.")


def appraisal(d: str, who: str):
    st.header(f"{who} Appraisal & AI Review Assistant")
    df = people()
    dept_emps = df[df["Department"] == d]
    emp_id = st.selectbox(
        "Employee Being Appraised",
        dept_emps["ID"].tolist() if not dept_emps.empty else df["ID"].tolist(),
        key=f"app_emp_{who}_{d}",
    )

    total = 0.0
    for k in DEPTS[d]["kpis"]:
        s = st.select_slider(f"{k[1]} ({k[2]}%)", [1, 2, 3, 4, 5], 3, key=f"{who}_{d}_{k[1]}")
        total += s * k[2] / 100.0
    beh = st.slider("Behaviours", 1, 5, 3, help=" | ".join(f"{a}: {b}" for a, b in SCALE.items()), key=f"beh_{who}_{d}")
    cli = st.slider("Client / team feedback", 1, 5, 3, key=f"cli_{who}_{d}")
    st.caption(
        "Bias check: judge the whole period, not last month (recency); rate each item separately (halo); "
        "do not default to 3 (central tendency) or inflate (leniency); ignore similarity to yourself; consider site complexity."
    )
    ev = st.text_area("Appraisal Feedback & Evidence (dates, tickets, audit results)", key=f"{who}_ev_{d}")
    score = round(0.65 * total + 0.25 * beh + 0.10 * cli, 2)
    st.metric("Weighted Appraisal Score", score)

    c_ai1, c_ai2, c_ai3 = st.columns(3)

    if c_ai1.button("AI Feature 2: Analyze Feedback"):
        miss = []
        if len(ev.split()) < 20:
            miss.append("feedback is brief (<20 words) and needs concrete examples")
        if not any(ch.isdigit() for ch in ev):
            miss.append("missing specific metrics, dates, or counts")
        fb_default = (
            "Issues found: " + "; ".join(miss) + ". Add specific dates, ticket/SLA numbers, and observable behaviours."
            if miss
            else "Feedback includes metrics/detail. Verify coverage across the full review period without recency bias."
        )
        st.session_state[f"fb_analysis_{who}"] = ai(
            "Analyze this appraisal feedback. Identify vague phrasing, missing evidence, potential rater bias, and specific improvements needed.",
            f"Feedback: {ev or '[Empty]'}",
            fb_default,
        )

    if c_ai2.button("AI Feature 3: Performance Summary"):
        sum_default = (
            f"Summary for {emp_id} (Score {score}/5): Demonstrates baseline delivery across core tasks. "
            f"Strengths: task execution against stated criteria. Weaknesses / Development needs: document measurable outcomes and strengthen proactive stakeholder follow-through."
        )
        st.session_state[f"perf_summary_{who}"] = ai(
            "Generate a concise performance summary covering overall performance, key strengths, weaknesses/areas to watch, and development requirements without altering the numerical score.",
            f"Employee: {emp_id}, Department: {d}, Score: {score}/5, Evidence: {ev}",
            sum_default,
        )

    if c_ai3.button("AI Feature 4: Learning Recommendations"):
        lrn_default = (
            f"Recommended training for {emp_id} ({d}):\n"
            f"1. Operational KPI & SLA Execution Workshop (practical target tracking & root-cause analysis).\n"
            f"2. Evidence-Based Communication & Client Escalation module.\n"
            f"3. Shadowing/coaching pairing with a senior {d} lead."
        )
        st.session_state[f"learn_rec_{who}"] = ai(
            "Recommend 3 targeted training programmes or development actions based on competency gaps and appraisal evidence.",
            f"Employee: {emp_id}, Department: {d}, Score: {score}/5, Evidence: {ev}",
            lrn_default,
        )

    for key_prefix, label in [
        (f"fb_analysis_{who}", "AI Feedback Analysis"),
        (f"perf_summary_{who}", "AI Performance Summary"),
        (f"learn_rec_{who}", "AI Learning Recommendations"),
    ]:
        if key_prefix in st.session_state:
            st.info(f"**{label}**\n\n{st.session_state[key_prefix]}")

    new_rev_status = st.selectbox("Update Review Status", ["Submitted", "Completed"], key=f"rev_st_{who}_{d}")
    if st.button("Submit Appraisal", key=f"sub_app_{who}_{d}"):
        if ev.strip():
            mask = st.session_state.employees["ID"] == emp_id
            st.session_state.employees.loc[mask, "Current_Score"] = score
            st.session_state.employees.loc[mask, "Rating"] = int(round(max(1, min(5, score))))
            st.session_state.employees.loc[mask, "Review_Status"] = new_rev_status
            log("appraisal", f"{who} -> {emp_id} ({d}): score {score}, status {new_rev_status}")
            st.success(f"Appraisal submitted for {emp_id} (Score: {score}, Status: {new_rev_status}).")
        else:
            st.error("Evidence is required before submitting.")


def performance_history_and_status(role: str, d: str):
    st.header("Performance History & Review Status Tracker")
    df = people().copy()
    if role == "Manager":
        df = df[df["Department"] == d]

    st.subheader("Review Status Tracker")
    s_counts = df["Review_Status"].value_counts()
    k1, k2, k3 = st.columns(3)
    k1.metric("Pending Appraisals", int(s_counts.get("Pending", 0)))
    k2.metric("Submitted Appraisals", int(s_counts.get("Submitted", 0)))
    k3.metric("Completed Appraisals", int(s_counts.get("Completed", 0)))

    st.dataframe(
        df[["ID", "Name", "Department", "Designation", "Manager", "Review_Status", "Current_Score"]],
        hide_index=True,
        use_container_width=True,
    )

    st.divider()
    st.subheader("Previous Appraisal Scores & Performance Trends")
    if df.empty:
        st.info("No employee records available.")
        return

    selected_emp = st.selectbox("Select Employee to Inspect Trend", df["ID"].tolist())
    emp_row = df[df["ID"] == selected_emp].iloc[0]
    trend_df = pd.DataFrame(
        {
            "Cycle": ["H1 2025", "H2 2025", "Current"],
            "Score (1-5)": [emp_row["H1_2025"], emp_row["H2_2025"], emp_row["Current_Score"]],
        }
    ).set_index("Cycle")

    c_tr1, c_tr2 = st.columns([2, 1])
    c_tr1.line_chart(trend_df)
    c_tr2.dataframe(
        df[["ID", "Name", "Department", "H1_2025", "H2_2025", "Current_Score", "KPI_Achievement_Pct"]],
        hide_index=True,
        use_container_width=True,
    )


def development(role: str, d: str):
    st.header("Development (IDP) & AI Learning Recommendations")
    c = st.selectbox("Competency", list(COMP))
    a = st.text_input("Development Action")
    due = st.date_input("Due Date")
    if st.button("Add to IDP") and a:
        log("IDP", f"{c}: {a}, due {due}")
    history("IDP")

    st.subheader("AI Learning Programme Suggester")
    gap_focus = st.text_input("Competency Gap / Skill Need", value=f"{c} and SOP execution in {d}")
    if st.button("Recommend Learning Programmes"):
        st.session_state.idp_ai = ai(
            "Suggest structured training programmes, on-the-job assignments, and coaching steps to close this competency gap.",
            f"Department: {d}, Gap: {gap_focus}",
            f"1. {gap_focus} Practical Lab (2 weeks).\n2. Weekly 1:1 coaching check-ins with manager.\n3. Post-training audit review after 30 days.",
        )
    if "idp_ai" in st.session_state:
        st.info(st.session_state.idp_ai)

    if role != "Employee":
        st.divider()
        st.subheader("Performance Improvement Plan (PIP)")
        e = st.selectbox("Employee", people()["ID"])
        n = st.radio("Duration (Days)", [30, 60, 90], horizontal=True)
        gap = st.text_area("Gap, target and support")
        status = st.selectbox("Stage", ["Opened", "Weekly check-in", "Successful", "Extended", "Not met: HR review"])
        if st.button("Record PIP") and gap:
            log("PIP", f"{e}, {n} days, {status}: {gap}")
        history("PIP")


def dashboard(role: str, d: str):
    st.header("HR / Admin Performance Dashboard")
    df = people().copy()
    if role == "Manager":
        df = df[df["Department"] == d]
    if df.empty:
        st.info("No team data available for this department.")
        return

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Total Employees", len(df))
    m2.metric("Avg KPI Achievement", f"{df['KPI_Achievement_Pct'].mean():.1f}%")
    m3.metric("Avg Rating (1-5)", f"{df['Rating'].mean():.2f}")
    m4.metric("Completed Reviews", f"{(df['Review_Status'] == 'Completed').sum()} / {len(df)}")

    st.divider()
    v1, v2 = st.columns(2)

    with v1:
        st.subheader("KPI Achievement % by Department (Bar Chart)")
        dept_kpi = df.groupby("Department")["KPI_Achievement_Pct"].mean().round(1)
        st.bar_chart(dept_kpi)

    with v2:
        st.subheader("Review Status Breakdown (Pie Chart)")
        try:
            import matplotlib.pyplot as plt

            status_counts = df["Review_Status"].value_counts()
            fig, ax = plt.subplots(figsize=(4.5, 3.5))
            ax.pie(status_counts.values, labels=status_counts.index, autopct="%1.1f%%", startangle=90)
            ax.axis("equal")
            st.pyplot(fig)
        except Exception:
            st.bar_chart(df["Review_Status"].value_counts())

    st.subheader("Rating Distribution by Department")
    st.bar_chart(pd.crosstab(df["Rating"], df["Department"]), stack=False)

    st.subheader("Manager Calibration Summary")
    s = df.groupby("Manager")["Rating"].agg(Mean="mean", Count="count", Pct3=lambda x: round((x == 3).mean() * 100))
    s["Flag"] = ["Leniency?" if m > 3.6 else "Severity?" if m < 2.5 else "Central tendency?" if p >= 60 else "OK" for m, p in zip(s["Mean"], s["Pct3"])]
    st.dataframe(s.round(2), use_container_width=True)
    st.caption("Flags prompt calibration discussion; they never change a rating automatically.")

    c_low1, c_low2 = st.columns(2)
    c_low1.write("Mean by site complexity")
    c_low1.dataframe(df.groupby("Site")["Rating"].mean().round(2), use_container_width=True)
    c_low2.write("PIP watchlist (Rating <= 2)")
    c_low2.dataframe(df[df["Rating"] <= 2][["ID", "Name", "Department", "Manager", "Rating"]], hide_index=True, use_container_width=True)


def rewards(d: str):
    st.header("Rewards")
    st.subheader("Pay bands (annual ₹)")
    b = BANDS.assign(Spread_pct=((BANDS["Max"] / BANDS["Min"] - 1) * 100).round())
    st.dataframe(b, hide_index=True, use_container_width=True)
    st.caption("Illustrative only. Replace with cited market data and a job evaluation (point-factor) before submission.")

    st.subheader("Merit matrix: increment % by rating and compa-ratio")
    st.table(MERIT)
    g = st.selectbox("Grade", BANDS["Grade"])
    row = BANDS.set_index("Grade").loc[g]
    pay = st.number_input("Current annual pay", 100000, 5000000, int(row["Mid"]), step=10000, key="pay" + g)
    r = st.slider("Rating", 1, 5, 3)
    ach = st.slider("KPI achievement %", 50, 150, 100)
    gate = st.checkbox("Compliance gate met", True)
    cr = pay / row["Mid"]
    col = "Below 90%" if cr < 0.9 else "90-110%" if cr <= 1.1 else "Above 110%"
    curve = 0 if ach < 80 or not gate or r < 3 else 0.5 + (ach - 80) * 0.025 if ach < 100 else min(1 + (ach - 100) * 0.02, 1.5)
    inc = pay * DEPTS[d]["var"] / 100 * curve
    st.metric("Increment", f"{MERIT.loc[r, col]}% (compa-ratio {cr:.2f})")
    st.metric("Incentive", f"₹{inc:,.0f}")
    st.caption(f"{d}: target {DEPTS[d]['var']}% of pay; nil below 80% achievement, 50% at 80, 100% at 100, cap 150%.")

    st.subheader("Affordability")
    payroll = st.number_input("Annual payroll ₹", 1000000, 500000000, 20000000)
    pool = st.slider("Budget pool %", 5, 25, 15)
    cost = 6 + DEPTS[d]["var"]
    st.write(f"Merit 6% + target variable {DEPTS[d]['var']}% = {cost}% (₹{payroll * cost / 100:,.0f}): " + ("within budget" if cost <= pool else "over budget"))
    st.caption("Long-term incentive: consider a deferred retention bonus for Branch Managers.")


def slab(x: float, slabs: list) -> float:
    t = 0.0
    for i, (lo, rate) in enumerate(slabs):
        hi = slabs[i + 1][0] if i + 1 < len(slabs) else 1e12
        t += max(0.0, min(x, hi) - lo) * rate
    return t


def tax(gross: float, deductions: float):
    n = max(0.0, gross - 75000)
    tn = slab(n, [(0, 0), (4e5, 0.05), (8e5, 0.10), (12e5, 0.15), (16e5, 0.20), (20e5, 0.25), (24e5, 0.30)])
    tn = 0 if n <= 12e5 else min(tn, n - 12e5)
    o = max(0.0, gross - 50000 - deductions)
    to = 0 if o <= 5e5 else slab(o, [(0, 0), (2.5e5, 0.05), (5e5, 0.20), (10e5, 0.30)])
    return round(tn * 1.04), round(to * 1.04)


def ctc():
    st.header("Total rewards statement")
    annual = st.number_input("Annual CTC ₹ (fixed)", 200000, 4900000, 360000, step=10000)
    pct = st.slider("Basic + DA as % of CTC", 30, 70, 50)
    basic = annual * pct / 100 / 12
    m = annual / 12
    wage = basic
    for _ in range(20):
        pfw = min(wage, 25000)
        pf = 0.12 * pfw
        fees = 0.01 * pfw
        grat = wage * 15 / 26 / 12
        esi = 0.0325 * wage if wage <= 21000 else 0
        gross = m - pf - fees - grat - esi
        rem = gross + pf
        wage = max(basic, rem * 0.5)
    st.table(pd.DataFrame({"Monthly ₹": [basic, gross - basic, pf, fees, grat, esi, m]}, index=["Basic + DA", "HRA and allowances", "Employer PF", "EDLI and admin (approx.)", "Gratuity provision", "Employer ESI", "CTC"]).round())
    if wage > basic + 1:
        st.error(f"50% test fails: statutory wages are deemed ₹{wage:,.0f}; excess exclusions added back.")
    else:
        st.success("50% wage test passed")
    emp = 0.12 * min(wage, 25000)
    st.write(f"Employee PF ₹{emp:,.0f}/month. Benefits: group accident cover, uniform, training, wellbeing support (proposed).")
    extra = st.number_input("Old-regime deductions other than PF ₹", 0, 1000000, 0)
    new_t, old_t = tax(gross * 12, min(150000, emp * 12) + extra)
    st.metric("New regime tax / year", f"₹{new_t:,}")
    st.metric("Old regime tax / year", f"₹{old_t:,}")
    st.caption("Tax Year 2026-27; below age 60, resident; surcharge, HRA exemption and professional tax not modelled. Verify against primary sources.")


def appeals():
    st.header("Appeals and privacy")
    st.write("Raise within 7 days of rating -> HR review in 7 days -> panel (not the original rater) decides in 14 days.")
    t = st.text_area("Reason and evidence")
    if st.button("File appeal") and t:
        log("appeal", t)
    history("appeal")
    st.subheader("Privacy notice (DPDP Act, 2023)")
    st.write(
        "Purpose: performance review and development only. Access is role-based. You may seek access, correction or erasure, "
        "withdraw consent where it applies, and raise grievances with HR. Proposed retention: 3 years. AI drafts are advisory; "
        "a person makes every decision. Do not enter names or personal details in AI fields."
    )


init_state()
role = st.sidebar.selectbox("Demo role", ["Employee", "Manager", "HR / Admin"])
dept = st.sidebar.selectbox("Department", list(DEPTS))
render_ai_settings_sidebar()

pages = {
    "How you are assessed": guide,
    "My department": lambda: department(dept),
    "Employee Management": lambda: employee_management(role, dept),
    "Goals & KPI Calc": lambda: goals_and_kpi_calc(dept),
    "Self appraisal": lambda: appraisal(dept, "Self"),
    "Performance History & Status": lambda: performance_history_and_status(role, dept),
    "Development": lambda: development(role, dept),
    "Rewards": lambda: rewards(dept),
    "Total rewards / CTC": ctc,
    "Appeals and privacy": appeals,
}
if role != "Employee":
    pages["Manager appraisal"] = lambda: appraisal(dept, "Manager")
    pages["HR / Admin Dashboard"] = lambda: dashboard(role, dept)

st.sidebar.caption("Demo only: role switcher is not real authentication.")
pages[st.sidebar.radio("Page", list(pages))]()
