"""
app.py  — Streamlit ETL Monitoring Dashboard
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
    page_title="ETL Monitor · Adult Income",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

DB_CFG = dict(
    host=os.getenv("DWH_HOST", "localhost"),
    port=int(os.getenv("DWH_PORT", 5433)),
    dbname=os.getenv("DWH_DB", "dwh"),
    user=os.getenv("DWH_USER", "dwh_user"),
    password=os.getenv("DWH_PASS", "dwh_pass"),
)

@st.cache_resource(ttl=30)
def get_conn():
    return psycopg2.connect(**DB_CFG)

def query(sql):
    try:
        return pd.read_sql(sql, get_conn())
    except Exception:
        st.cache_resource.clear()
        return pd.read_sql(sql, get_conn())

with st.sidebar:
    st.title("📊 ETL Monitor")
    st.caption("Adult Income Pipeline")
    if st.button("🔄 Обновить"):
        st.cache_resource.clear()
        st.rerun()
    auto = st.toggle("Авто-обновление 30s", False)
    st.divider()
    try:
        get_conn()
        st.success("✅ DWH подключён")
    except Exception as e:
        st.error(f"❌ {e}")
    st.divider()
    st.caption(f"Обновлено: {datetime.now().strftime('%H:%M:%S')}")

if auto:
    time.sleep(30)
    st.rerun()

st.title("📊 ETL Pipeline — Adult Income Dataset")
st.divider()

tab1, tab2, tab3, tab4 = st.tabs(["🏥 Health", "🔍 Quality", "📈 Business", "📋 Logs"])

# ── TAB 1: Health ─────────────────────────────────────────────────────────────
with tab1:
    df_c = query("""
        SELECT 'raw' AS layer, COUNT(*) AS rows FROM raw.adult_income
        UNION ALL SELECT 'staging', COUNT(*) FROM staging.adult_income_clean
        UNION ALL SELECT 'mart_edu', COUNT(*) FROM mart.income_by_education
        UNION ALL SELECT 'mart_occ', COUNT(*) FROM mart.income_by_occupation
        UNION ALL SELECT 'mart_age', COUNT(*) FROM mart.income_by_age_group
        UNION ALL SELECT 'mart_gen', COUNT(*) FROM mart.income_by_gender
    """)

    raw_n = int(df_c[df_c.layer=="raw"].rows.values[0]) if not df_c.empty else 0
    stg_n = int(df_c[df_c.layer=="staging"].rows.values[0]) if not df_c.empty else 0
    pct   = round(stg_n/raw_n*100,1) if raw_n else 0

    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Raw rows",     f"{raw_n:,}")
    c2.metric("Staging rows", f"{stg_n:,}")
    c3.metric("Pass-through", f"{pct}%")
    c4.metric("Mart-таблиц",  "4")
    st.divider()

    col_l, col_r = st.columns(2)
    with col_l:
        st.subheader("Воронка: raw → staging")
        funnel_df = df_c[df_c.layer.isin(["raw","staging"])].copy()
        funnel_df["label"] = funnel_df.layer.map({"raw":"RAW","staging":"STAGING"})
        fig_f = go.Figure(go.Funnel(
            y=funnel_df.label, x=funnel_df.rows,
            textinfo="value+percent initial",
            marker=dict(color=["#636EFA","#00CC96"]),
        ))
        fig_f.update_layout(height=300, margin=dict(l=10,r=10,t=10,b=10))
        st.plotly_chart(fig_f, use_container_width=True)

    with col_r:
        st.subheader("Mart-таблицы (lollipop)")
        mart_df = df_c[df_c.layer.str.startswith("mart")].copy()
        mart_df["label"] = mart_df.layer.map({
            "mart_edu":"Education","mart_occ":"Occupation",
            "mart_age":"Age group","mart_gen":"Gender"})
        fig_lol = go.Figure()
        for _, row in mart_df.iterrows():
            fig_lol.add_shape(type="line",x0=0,x1=row.rows,
                              y0=row.label,y1=row.label,
                              line=dict(color="#aaa",width=2))
        fig_lol.add_trace(go.Scatter(
            x=mart_df.rows, y=mart_df.label, mode="markers",
            marker=dict(size=14,color="#EF553B"),
            text=mart_df.rows, textposition="middle right"))
        fig_lol.update_layout(height=300, showlegend=False,
                              xaxis_title="Строки",
                              margin=dict(l=10,r=10,t=10,b=10))
        st.plotly_chart(fig_lol, use_container_width=True)

    st.subheader("Последние запуски")
    df_run = query("SELECT dag_id,run_id,stage,status,rows_in,rows_out,ROUND(duration_sec,2) dur,created_at FROM raw.etl_log ORDER BY created_at DESC LIMIT 12")
    if df_run.empty:
        st.info("Запусков пока нет — триггерните DAG в Airflow.")
    else:
        def _col(v):
            return "background-color:#d4edda" if v=="success" else "background-color:#f8d7da"
        st.dataframe(df_run.style.applymap(_col,subset=["status"]), use_container_width=True)

# ── TAB 2: Quality ────────────────────────────────────────────────────────────
with tab2:
    dq = query("""
        SELECT COUNT(*) total,
               SUM((income IS NULL)::int) null_income,
               SUM((age<17 OR age>90)::int) age_out,
               SUM((hours_per_week<1 OR hours_per_week>99)::int) hrs_out,
               ROUND(AVG(age),1) avg_age,
               ROUND(AVG(hours_per_week),1) avg_hrs,
               ROUND(AVG(net_capital)::numeric,0) avg_cap
        FROM staging.adult_income_clean
    """)
    if not dq.empty and dq.total.values[0]:
        r = dq.iloc[0]
        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Всего строк",     f"{int(r.total):,}")
        k2.metric("NULL income",     int(r.null_income))
        k3.metric("Выбросы возраст", int(r.age_out))
        k4.metric("Выбросы часы",    int(r.hrs_out))
        k5,k6,k7 = st.columns(3)
        k5.metric("Средний возраст",  r.avg_age)
        k6.metric("Средние часы/нед", r.avg_hrs)
        k7.metric("Средний капитал",  f"${int(r.avg_cap):,}")
    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Гистограмма часов работы")
        df_hrs = query("SELECT hours_per_week FROM staging.adult_income_clean")
        if not df_hrs.empty:
            fig_h = px.histogram(df_hrs, x="hours_per_week", nbins=45,
                                 color_discrete_sequence=["#636EFA"],
                                 labels={"hours_per_week":"Часов/нед"})
            fig_h.update_traces(marker_line_width=0.3,marker_line_color="white")
            fig_h.update_layout(height=340,showlegend=False,margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_h, use_container_width=True)

    with col_b:
        st.subheader("Sunburst: доход × пол")
        bal = query("""
            SELECT CASE WHEN income THEN '>50K' ELSE '<=50K' END AS income_class,
                   gender, COUNT(*) cnt
            FROM staging.adult_income_clean GROUP BY 1,2
        """)
        if not bal.empty:
            fig_sb = px.sunburst(bal, path=["income_class","gender"], values="cnt",
                                 color="income_class",
                                 color_discrete_map={">50K":"#00CC96","<=50K":"#EF553B"})
            fig_sb.update_layout(height=340,margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_sb, use_container_width=True)

    st.divider()
    st.subheader("Тепловая карта: % >50K по образованию и возрасту")
    hm = query("""
        SELECT age_group, education,
               ROUND(AVG(income::int)*100,1) pct
        FROM staging.adult_income_clean
        GROUP BY age_group, education
    """)
    if not hm.empty:
        pivot = hm.pivot(index="education",columns="age_group",values="pct").fillna(0)
        fig_hm = px.imshow(pivot, text_auto=".1f",
                           color_continuous_scale="RdYlGn",
                           labels={"color":"% >50K"}, aspect="auto")
        fig_hm.update_layout(height=450,margin=dict(l=10,r=10,t=10,b=10))
        st.plotly_chart(fig_hm, use_container_width=True)

# ── TAB 3: Business ───────────────────────────────────────────────────────────
with tab3:
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("% >50K по образованию")
        edu = query("SELECT education,high_income_pct,total FROM mart.income_by_education ORDER BY high_income_pct")
        if not edu.empty:
            fig_edu = px.bar(edu, x="high_income_pct", y="education", orientation="h",
                             color="high_income_pct", color_continuous_scale="Viridis",
                             text="high_income_pct",
                             labels={"high_income_pct":"% >50K","education":""})
            fig_edu.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
            fig_edu.update_layout(height=460,showlegend=False,coloraxis_showscale=False,
                                  margin=dict(l=10,r=60,t=10,b=10))
            st.plotly_chart(fig_edu, use_container_width=True)

    with col_b:
        st.subheader("Bubble: профессии — возраст vs доход")
        occ = query("SELECT occupation,high_income_pct,avg_age,total FROM mart.income_by_occupation")
        if not occ.empty:
            fig_bub = px.scatter(occ, x="avg_age", y="high_income_pct",
                                 size="total", color="high_income_pct",
                                 hover_name="occupation", text="occupation",
                                 color_continuous_scale="Sunset", size_max=55,
                                 labels={"avg_age":"Средний возраст","high_income_pct":"% >50K"})
            fig_bub.update_traces(textposition="top center",textfont=dict(size=9))
            fig_bub.update_layout(height=460,showlegend=False,coloraxis_showscale=False,
                                  margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_bub, use_container_width=True)

    st.divider()
    col_c, col_d = st.columns(2)
    with col_c:
        st.subheader("Area: % >50K по возрастным группам")
        age = query("SELECT age_group,high_income_pct,avg_capital FROM mart.income_by_age_group ORDER BY age_group")
        if not age.empty:
            fig_area = go.Figure()
            fig_area.add_trace(go.Scatter(
                x=age.age_group, y=age.high_income_pct,
                mode="lines+markers+text", fill="tozeroy",
                fillcolor="rgba(99,110,250,0.15)",
                line=dict(color="#636EFA",width=2.5),
                marker=dict(size=10,color="#636EFA"),
                text=age.high_income_pct.round(1).astype(str)+"%",
                textposition="top center"))
            fig_area.update_layout(height=340,showlegend=False,
                                   yaxis_title="% >50K",xaxis_title="Возраст",
                                   margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_area, use_container_width=True)

    with col_d:
        st.subheader("Гендер: доход и часы (dual-axis)")
        gen = query("SELECT gender,high_income_pct,avg_hours FROM mart.income_by_gender")
        if not gen.empty:
            fig_g = make_subplots(specs=[[{"secondary_y":True}]])
            fig_g.add_trace(go.Bar(name="% >50K",x=gen.gender,y=gen.high_income_pct,
                                   marker_color=["#636EFA","#EF553B"],
                                   text=gen.high_income_pct.round(1),textposition="outside"),
                            secondary_y=False)
            fig_g.add_trace(go.Scatter(name="Ср. часов/нед",x=gen.gender,y=gen.avg_hours,
                                       mode="lines+markers",
                                       line=dict(color="#FFA15A",width=3,dash="dot"),
                                       marker=dict(size=12)),
                            secondary_y=True)
            fig_g.update_layout(height=340,legend=dict(x=0.01,y=0.99),
                                 margin=dict(l=10,r=10,t=10,b=10))
            fig_g.update_yaxes(title_text="% >50K",secondary_y=False)
            fig_g.update_yaxes(title_text="Часов/нед",secondary_y=True)
            st.plotly_chart(fig_g, use_container_width=True)

    st.divider()
    st.subheader("Radar: топ-10 профессий по % >50K")
    top10 = query("SELECT occupation,high_income_pct FROM mart.income_by_occupation ORDER BY high_income_pct DESC LIMIT 10")
    if not top10.empty:
        fig_r = go.Figure(go.Scatterpolar(
            r=top10.high_income_pct, theta=top10.occupation,
            fill="toself", fillcolor="rgba(0,204,150,0.18)",
            line=dict(color="#00CC96",width=2),
            marker=dict(size=7,color="#00CC96")))
        fig_r.update_layout(polar=dict(radialaxis=dict(visible=True,range=[0,100])),
                             height=420,margin=dict(l=40,r=40,t=20,b=20),showlegend=False)
        st.plotly_chart(fig_r, use_container_width=True)

# ── TAB 4: Logs ───────────────────────────────────────────────────────────────
with tab4:
    df_logs = query("""
        SELECT id,dag_id,run_id,stage,status,rows_in,rows_out,
               ROUND(duration_sec,2) dur,error_msg,created_at
        FROM raw.etl_log ORDER BY created_at DESC LIMIT 300
    """)
    if df_logs.empty:
        st.info("Нет записей. Запустите DAG в Airflow.")
    else:
        k1,k2,k3,k4 = st.columns(4)
        k1.metric("Всего запусков", len(df_logs))
        k2.metric("Успешно",        (df_logs.status=="success").sum())
        fail = (df_logs.status=="failed").sum()
        k3.metric("Ошибок",         fail, delta="⚠️" if fail else "✅")
        k4.metric("Средняя длит.",  f"{df_logs.dur.mean():.2f}s")

        st.divider()
        col_a, col_b = st.columns(2)
        with col_a:
            st.subheader("Статусы по стадиям")
            by_s = df_logs.groupby(["stage","status"]).size().reset_index(name="cnt")
            fig_s = px.bar(by_s, x="stage", y="cnt", color="status", text="cnt",
                           color_discrete_map={"success":"#00CC96","failed":"#EF553B"},
                           barmode="stack",labels={"cnt":"Запусков","stage":"Стадия"})
            fig_s.update_traces(textposition="inside")
            fig_s.update_layout(height=320,margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_s, use_container_width=True)

        with col_b:
            st.subheader("Box-plot длительности по стадиям")
            fig_bx = px.box(df_logs, x="stage", y="dur", color="stage", points="all",
                            color_discrete_sequence=px.colors.qualitative.Pastel,
                            labels={"dur":"Секунды","stage":"Стадия"})
            fig_bx.update_layout(height=320,showlegend=False,
                                  margin=dict(l=10,r=10,t=10,b=10))
            st.plotly_chart(fig_bx, use_container_width=True)

        st.subheader("Таблица логов")
        def _c(v):
            return "background-color:#d4edda" if v=="success" else "background-color:#f8d7da"
        st.dataframe(df_logs.drop(columns=["id"]).style.applymap(_c,subset=["status"]),
                     use_container_width=True)
        st.download_button("⬇️ Скачать CSV",
                           df_logs.to_csv(index=False).encode(),
                           "etl_logs.csv","text/csv")
