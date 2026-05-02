"""
streamlit/app.py — ETL Pipeline Monitoring Dashboard
"""
import os, time
import psycopg2
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime

st.set_page_config(
    page_title="Adult Income ETL Monitor",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_CFG = dict(
    host=os.getenv("POSTGRES_HOST", "localhost"),
    port=int(os.getenv("POSTGRES_PORT", 5432)),
    dbname=os.getenv("POSTGRES_DB", "etl_db"),
    user=os.getenv("POSTGRES_USER", "etl_user"),
    password=os.getenv("POSTGRES_PASSWORD", "etl_pass"),
)

@st.cache_resource(ttl=30)
def get_conn():
    return psycopg2.connect(**DB_CFG)

def query(sql):
    try:
        return pd.read_sql(sql, get_conn())
    except Exception:
        st.cache_resource.clear()
        try:
            return pd.read_sql(sql, get_conn())
        except Exception as e:
            return pd.DataFrame()

# ── Sidebar ───────────────────────────────────────────────────────────
with st.sidebar:
    st.title("📊 ETL Monitor")
    st.caption("Adult Income Pipeline")
    if st.button("🔄 Обновить данные"):
        st.cache_resource.clear()
        st.rerun()
    auto = st.toggle("Авто-обновление 30s", False)
    st.divider()
    try:
        get_conn()
        st.success("✅ PostgreSQL подключён")
    except Exception as e:
        st.error(f"❌ {e}")
    st.divider()
    st.caption(f"Обновлено: {datetime.now().strftime('%H:%M:%S')}")

if auto:
    time.sleep(30)
    st.rerun()

st.title("📊 ETL Pipeline — Adult Income")
st.divider()

tab1, tab2, tab3, tab4 = st.tabs(["🏥 Health", "🔍 Quality", "📈 Business", "📋 Logs"])

# ══════════════════════════════════════════════════════════
# TAB 1 — Health
# ══════════════════════════════════════════════════════════
with tab1:
    raw_df  = query("SELECT COUNT(*) n FROM raw_adult_income")
    dwh_df  = query("SELECT COUNT(*) n FROM dwh_adult_income")
    runs_df = query("SELECT COUNT(*) n FROM etl_run_log")
    ok_df   = query("SELECT COUNT(*) n FROM etl_run_log WHERE status='success'")

    raw_n  = int(raw_df.n.values[0])  if not raw_df.empty  else 0
    dwh_n  = int(dwh_df.n.values[0])  if not dwh_df.empty  else 0
    runs_n = int(runs_df.n.values[0]) if not runs_df.empty else 0
    ok_n   = int(ok_df.n.values[0])   if not ok_df.empty   else 0
    pct    = round(dwh_n / raw_n * 100, 1) if raw_n else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Raw строки",    f"{raw_n:,}")
    c2.metric("DWH строки",    f"{dwh_n:,}")
    c3.metric("Pass-through",  f"{pct}%")
    c4.metric("Успешных runs", f"{ok_n}/{runs_n}")
    st.divider()

    col_l, col_r = st.columns(2)

    with col_l:
        st.subheader("Воронка: raw → DWH")
        # FUNNEL
        fig_f = go.Figure(go.Funnel(
            y=["RAW", "DWH"],
            x=[raw_n, dwh_n],
            textinfo="value+percent initial",
            marker=dict(color=["#636EFA", "#00CC96"]),
        ))
        fig_f.update_layout(height=300, margin=dict(l=10,r=10,t=10,b=10))
        st.plotly_chart(fig_f, use_container_width=True)

    with col_r:
        st.subheader("Work intensity — treemap")
        # TREEMAP
        wi = query("""
            SELECT work_intensity, income, COUNT(*) cnt
            FROM dwh_adult_income GROUP BY work_intensity, income
        """)
        if not wi.empty:
            fig_tm = px.treemap(wi, path=["work_intensity","income"], values="cnt",
                                color="cnt", color_continuous_scale="Blues")
            fig_tm.update_layout(height=300, margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_tm, use_container_width=True)
        else:
            st.info("Нет данных. Запустите ETL:\n\n    docker compose run --rm etl")

    st.subheader("Последние ETL-запуски")
    df_runs = query("""
        SELECT run_id, dag_id, status, rows_extracted, rows_loaded,
               rows_failed, started_at, finished_at
        FROM etl_run_log ORDER BY started_at DESC LIMIT 10
    """)
    if df_runs.empty:
        st.info("Нет запусков. Выполните:\n\n    docker compose run --rm etl")
    else:
        def _c(v):
            return "background-color:#d4edda" if v=="success" else \
                   "background-color:#f8d7da" if v=="failed" else ""
        st.dataframe(df_runs.style.applymap(_c, subset=["status"]),
                     use_container_width=True)

# ══════════════════════════════════════════════════════════
# TAB 2 — Quality
# ══════════════════════════════════════════════════════════
with tab2:
    dq = query("""
        SELECT COUNT(*) total,
               SUM((income IS NULL)::int)                          null_income,
               SUM((age < 17 OR age > 90)::int)                    age_out,
               SUM((hours_per_week < 1 OR hours_per_week > 99)::int) hrs_out,
               ROUND(AVG(age),1)             avg_age,
               ROUND(AVG(hours_per_week),1)  avg_hrs,
               ROUND(AVG(net_capital)::numeric,0) avg_cap
        FROM dwh_adult_income
    """)

    if not dq.empty and dq.total.values[0]:
        r = dq.iloc[0]
        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Всего строк DWH",  f"{int(r.total):,}")
        k2.metric("NULL income",      int(r.null_income))
        k3.metric("Выбросы возраст",  int(r.age_out))
        k4.metric("Выбросы часы",     int(r.hrs_out))
        k5,k6,k7 = st.columns(3)
        k5.metric("Ср. возраст",      r.avg_age)
        k6.metric("Ср. часов/нед",    r.avg_hrs)
        k7.metric("Ср. чист. капитал",f"${int(r.avg_cap):,}")
    else:
        st.info("Нет данных — запустите ETL.")
    st.divider()

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Гистограмма: часы работы")
        df_h = query("SELECT hours_per_week FROM dwh_adult_income")
        if not df_h.empty:
            fig_hist = px.histogram(df_h, x="hours_per_week", nbins=45,
                                    color_discrete_sequence=["#636EFA"],
                                    labels={"hours_per_week":"Часов/нед"})
            fig_hist.update_traces(marker_line_width=0.3, marker_line_color="white")
            fig_hist.update_layout(height=340, showlegend=False,
                                   margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_hist, use_container_width=True)

    with col_b:
        st.subheader("Sunburst: доход × пол")
        sb = query("""
            SELECT income, gender, COUNT(*) cnt
            FROM dwh_adult_income GROUP BY income, gender
        """)
        if not sb.empty:
            fig_sb = px.sunburst(sb, path=["income","gender"], values="cnt",
                                 color="income",
                                 color_discrete_map={">50K":"#00CC96","<=50K":"#EF553B"})
            fig_sb.update_layout(height=340, margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_sb, use_container_width=True)

    st.divider()
    st.subheader("Тепловая карта: % >50K по образованию и возрасту")
    hm = query("""
        SELECT age_group, education,
               ROUND(AVG(income_binary)*100,1) pct
        FROM dwh_adult_income
        GROUP BY age_group, education
    """)
    if not hm.empty:
        pivot = hm.pivot(index="education", columns="age_group", values="pct").fillna(0)
        fig_hm = px.imshow(pivot, text_auto=".1f",
                           color_continuous_scale="RdYlGn",
                           labels={"color":"% >50K"}, aspect="auto")
        fig_hm.update_layout(height=430, margin=dict(l=10,r=10,t=10,b=10))
        st.plotly_chart(fig_hm, use_container_width=True)

# ══════════════════════════════════════════════════════════
# TAB 3 — Business
# ══════════════════════════════════════════════════════════
with tab3:
    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("% >50K по образованию")
        edu = query("""
            SELECT education,
                   ROUND(AVG(income_binary)*100,1) pct,
                   COUNT(*) total
            FROM dwh_adult_income GROUP BY education ORDER BY pct
        """)
        if not edu.empty:
            fig_edu = px.bar(edu, x="pct", y="education", orientation="h",
                             color="pct", color_continuous_scale="Viridis",
                             text="pct", labels={"pct":"% >50K","education":""})
            fig_edu.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_edu.update_layout(height=460, showlegend=False,
                                  coloraxis_showscale=False,
                                  margin=dict(l=10,r=60,t=10,b=10))
            st.plotly_chart(fig_edu, use_container_width=True)

    with col_b:
        st.subheader("Bubble: профессии — возраст vs доход")
        occ = query("""
            SELECT occupation,
                   ROUND(AVG(income_binary)*100,1) pct,
                   ROUND(AVG(age),1) avg_age,
                   COUNT(*) total
            FROM dwh_adult_income GROUP BY occupation
        """)
        if not occ.empty:
            fig_bub = px.scatter(occ, x="avg_age", y="pct",
                                 size="total", color="pct",
                                 hover_name="occupation", text="occupation",
                                 color_continuous_scale="Sunset", size_max=55,
                                 labels={"avg_age":"Ср. возраст","pct":"% >50K"})
            fig_bub.update_traces(textposition="top center", textfont=dict(size=9))
            fig_bub.update_layout(height=460, showlegend=False,
                                  coloraxis_showscale=False,
                                  margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_bub, use_container_width=True)

    st.divider()
    col_c, col_d = st.columns(2)

    with col_c:
        st.subheader("Area: % >50K по возрастным группам")
        age = query("""
            SELECT age_group,
                   ROUND(AVG(income_binary)*100,1) pct
            FROM dwh_adult_income GROUP BY age_group ORDER BY age_group
        """)
        if not age.empty:
            fig_area = go.Figure()
            fig_area.add_trace(go.Scatter(
                x=age.age_group, y=age.pct,
                mode="lines+markers+text", fill="tozeroy",
                fillcolor="rgba(99,110,250,0.15)",
                line=dict(color="#636EFA", width=2.5),
                marker=dict(size=10, color="#636EFA"),
                text=age.pct.round(1).astype(str)+"%",
                textposition="top center",
            ))
            fig_area.update_layout(height=340, showlegend=False,
                                   yaxis_title="% >50K", xaxis_title="Возраст",
                                   margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_area, use_container_width=True)

    with col_d:
        st.subheader("Dual-axis: гендер — доход и часы")
        gen = query("""
            SELECT gender,
                   ROUND(AVG(income_binary)*100,1) pct,
                   ROUND(AVG(hours_per_week),1) avg_hrs
            FROM dwh_adult_income GROUP BY gender
        """)
        if not gen.empty:
            fig_g = make_subplots(specs=[[{"secondary_y": True}]])
            fig_g.add_trace(
                go.Bar(name="% >50K", x=gen.gender, y=gen.pct,
                       marker_color=["#636EFA","#EF553B"],
                       text=gen.pct.round(1), textposition="outside"),
                secondary_y=False)
            fig_g.add_trace(
                go.Scatter(name="Ср. часов/нед", x=gen.gender, y=gen.avg_hrs,
                           mode="lines+markers",
                           line=dict(color="#FFA15A", width=3, dash="dot"),
                           marker=dict(size=14)),
                secondary_y=True)
            fig_g.update_layout(height=340, legend=dict(x=0.01,y=0.99),
                                 margin=dict(l=10,r=10,t=10,b=10))
            fig_g.update_yaxes(title_text="% >50K", secondary_y=False)
            fig_g.update_yaxes(title_text="Часов/нед", secondary_y=True)
            st.plotly_chart(fig_g, use_container_width=True)

    st.divider()
    st.subheader("Radar: топ-10 профессий по % >50K")
    top10 = query("""
        SELECT occupation, ROUND(AVG(income_binary)*100,1) pct
        FROM dwh_adult_income GROUP BY occupation ORDER BY pct DESC LIMIT 10
    """)
    if not top10.empty:
        fig_r = go.Figure(go.Scatterpolar(
            r=top10.pct, theta=top10.occupation,
            fill="toself", fillcolor="rgba(0,204,150,0.18)",
            line=dict(color="#00CC96", width=2),
            marker=dict(size=7, color="#00CC96"),
        ))
        fig_r.update_layout(
            polar=dict(radialaxis=dict(visible=True, range=[0,100])),
            height=440, showlegend=False,
            margin=dict(l=60,r=60,t=20,b=20),
        )
        st.plotly_chart(fig_r, use_container_width=True)

# ══════════════════════════════════════════════════════════
# TAB 4 — Logs
# ══════════════════════════════════════════════════════════
with tab4:
    df_logs = query("""
        SELECT run_id, dag_id, task_id, status,
               rows_extracted, rows_loaded, rows_failed,
               started_at, finished_at,
               ROUND(EXTRACT(EPOCH FROM (finished_at - started_at))::numeric, 2) dur_sec,
               error_message
        FROM etl_run_log ORDER BY started_at DESC LIMIT 200
    """)

    if df_logs.empty:
        st.info("Нет записей. Запустите пайплайн:\n\n    docker compose run --rm etl")
    else:
        total = len(df_logs)
        succ  = (df_logs.status == "success").sum()
        fail  = (df_logs.status == "failed").sum()
        avg_d = df_logs.dur_sec.dropna().mean()

        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Всего запусков", total)
        k2.metric("Успешно",        succ)
        k3.metric("Ошибок",         fail, delta="⚠️" if fail else "✅")
        k4.metric("Ср. длит. (s)", f"{avg_d:.1f}" if not pd.isna(avg_d) else "—")

        st.divider()
        col_a, col_b = st.columns(2)

        with col_a:
            st.subheader("Статусы запусков")
            by_s = df_logs.groupby("status").size().reset_index(name="cnt")
            fig_s = px.bar(by_s, x="status", y="cnt", color="status", text="cnt",
                           color_discrete_map={"success":"#00CC96","failed":"#EF553B",
                                               "running":"#FFA15A"},
                           labels={"cnt":"Запусков","status":"Статус"})
            fig_s.update_traces(textposition="outside")
            fig_s.update_layout(height=300, showlegend=False,
                                 margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_s, use_container_width=True)

        with col_b:
            st.subheader("Box-plot: длительность запусков")
            df_dur = df_logs.dropna(subset=["dur_sec"])
            if not df_dur.empty:
                fig_bx = px.box(df_dur, x="status", y="dur_sec", color="status",
                                points="all",
                                color_discrete_map={"success":"#00CC96","failed":"#EF553B"},
                                labels={"dur_sec":"Секунды","status":"Статус"})
                fig_bx.update_layout(height=300, showlegend=False,
                                      margin=dict(l=10,r=10,t=10,b=10))
                st.plotly_chart(fig_bx, use_container_width=True)

        st.subheader("Таблица логов")
        def _c2(v):
            return "background-color:#d4edda" if v=="success" else \
                   "background-color:#f8d7da" if v=="failed" else ""
        show_cols = [c for c in df_logs.columns if c != "error_message"]
        st.dataframe(df_logs[show_cols].style.applymap(_c2, subset=["status"]),
                     use_container_width=True)
        st.download_button("⬇️ Скачать CSV",
                           df_logs.to_csv(index=False).encode(),
                           "etl_logs.csv", "text/csv")
