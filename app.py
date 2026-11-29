import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TOC & SPC Stress-Test | Операционная аналитика", page_icon="📈", layout="wide")

# --- КАСТОМНЫЙ CSS ДЛЯ ПРЕМИАЛЬНОГО ВИДА ---
st.markdown("""
<style>
    .stApp { background-color: #F4F6F9; color: #1E293B; }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        padding: 28px 32px; border-radius: 14px; color: #FFFFFF;
        margin-bottom: 24px; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.15);
    }
    .hero-banner h1 { color: #FFFFFF !important; font-size: 28px !important; margin: 0 0 8px 0 !important; font-weight: 700; }
    .hero-banner p { color: #CBD5E1 !important; font-size: 15px !important; margin: 0 !important; }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF; border: 1px solid #E2E8F0;
        padding: 18px 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    section[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-banner">
    <h1>📈 Операционный стресс-тест бизнес-процесса</h1>
    <p>Имитационная модель: Теория ограничений (DBR) • Карты Шухарта-Уилера (SPC) • Тяжелые хвосты (Степенные ряды)</p>
</div>
""", unsafe_allow_html=True)

# --- БОКОВАЯ ПАНЕЛЬ ---
st.sidebar.markdown("### 🎛️ Панель управления")
with st.sidebar.expander("1. Поток и Буфер TOC", expanded=True):
    num_stages = st.slider("Количество этапов", 2, 12, 5)
    demand = st.number_input("Входящий спрос (заказов/час)", 1.0, 1000.0, 10.0, 1.0)
    buffer_target = st.number_input("Защитный буфер перед Барабаном (ед.)", 0.0, 500.0, 16.0, 2.0)

with st.sidebar.expander("2. Экономика (Throughput Accounting)", expanded=True):
    throughput_per_unit = st.number_input("Проход / маржа с 1 заказа (₽)", 10.0, 1000000.0, 1500.0, 100.0)
    fixed_opex = st.number_input("Постоянные расходы OPEX (₽/час)", 0.0, 1000000.0, 8000.0, 500.0)
    holding_cost_rate = st.number_input("Стоимость заморозки 1 ед. в WIP (₽/час)", 0.0, 50000.0, 50.0, 10.0)
    rope_cost_per_hour = st.number_input("Затраты на Канат TOC (₽/час)", 0.0, 50000.0, 200.0, 50.0)

with st.sidebar.expander("3. Горизонт и PRO-доступ", expanded=True):
    access_key = st.text_input("Ключ доступа (PRO-режим)", type="password")
    if access_key == "START2026":
        st.success("PRO-режим активен (до 1000 ч.)")
        hours = st.slider("Горизонт прогноза (часов)", 40, 1000, 400, 20)
    else:
        st.caption("Демо-версия: 40 ч. (1 неделя). Для 1000 ч. введите ключ.")
        hours = 40
# --- НАСТРОЙКА ЭТАПОВ ---
with st.expander("⚙️ Архитектура процесса: мощности и вариабельность этапов", expanded=False):
    stages_data = []
    h1, h2, h3, h4 = st.columns([3, 2, 3, 2])
    h1.markdown("**Название этапа**")
    h2.markdown("**Мощность (ед./ч)**")
    h3.markdown("**Модель вариабельности**")
    h4.markdown("**Разброс (CV %)**")
    for i in range(num_stages):
        c1, c2, c3, c4 = st.columns([3, 2, 3, 2])
        def_cap = 8.0 if (i == 2 and num_stages >= 3) else 10.0
        def_name = f"Этап {i+1}" + (" (Узкое место)" if i == 2 else "")
        name = c1.text_input(f"n_{i}", value=def_name, key=f"name_{i}", label_visibility="collapsed")
        cap = c2.number_input(f"c_{i}", 0.5, 1000.0, def_cap, 0.5, key=f"cap_{i}", label_visibility="collapsed")
        dist = c3.selectbox(f"d_{i}", ["Нормальный шум (SPC)", "Степенной закон (Черные лебеди)"], key=f"dist_{i}", label_visibility="collapsed")
        cv_p = c4.number_input(f"v_{i}", 0, 100, 25, 5, key=f"cv_{i}", label_visibility="collapsed")
        stages_data.append({"index": i, "name": name, "capacity": cap, "dist_type": dist, "cv": cv_p / 100.0})

bottleneck = min(stages_data, key=lambda x: x["capacity"])
bn_idx, bn_name, bn_cap = bottleneck["index"], bottleneck["name"], bottleneck["capacity"]

st.info(f"🎯 **Диагностика ограничения (Барабан TOC):** **{bn_name}** (мощность **{bn_cap} ед./час**) • Защитный буфер: **{buffer_target} ед.**")

# --- СИМУЛЯЦИЯ ---
def run_simulation(use_dbr: bool, total_hours: int, dt: float = 1.0):
    steps = int(total_hours / dt)
    n = len(stages_data)
    rngs = [np.random.default_rng(111 * (i + 1)) for i in range(n)]
    wips = np.zeros(n - 1)
    fg, net_profit, starv = 0.0, 0.0, 0
    history = []
    prev_bn_flow = bn_cap
    for step in range(steps):
        t = (step + 1) * dt
        cur_buf = float(np.sum(wips[:bn_idx])) if bn_idx > 0 else 0.0
        rope_limit = (prev_bn_flow + max(0.0, buffer_target - cur_buf)) / dt if use_dbr else float('inf')
        flows = np.zeros(n)
        for i in range(n):
            cap, cv, dtype, rng = stages_data[i]["capacity"], stages_data[i]["cv"], stages_data[i]["dist_type"], rngs[i]
            if dtype == "Нормальный шум (SPC)":
                raw = max(0.0, rng.normal(cap, cap * cv))
            else:
                raw = (cap / (rng.pareto(1.5) + 2.0)) if rng.random() < (cv * 0.25) else max(0.0, rng.normal(cap, cap * cv * 0.5))
            flows[i] = min(raw, rope_limit) if (i == 0 and use_dbr) else (raw if i == 0 else min(raw, wips[i - 1] / dt))
        if bn_idx > 0 and (wips[bn_idx - 1] / dt) < bn_cap * 0.9:
            starv += 1
        shipments = min(demand, fg / dt)
        for i in range(n - 1):
            wips[i] = max(0.0, wips[i] + (flows[i] - flows[i + 1]) * dt)
        fg = max(0.0, fg + (flows[-1] - shipments) * dt)
        tot_wip = float(np.sum(wips))
        net_profit += (shipments * throughput_per_unit - fixed_opex - tot_wip * holding_cost_rate - (rope_cost_per_hour if use_dbr else 0.0)) * dt
        prev_bn_flow = flows[bn_idx]
        history.append({"Час": t, "WIP": tot_wip, "Выход": flows[bn_idx], "Прибыль": net_profit})
    return pd.DataFrame(history), starv
df_chaos, starv_chaos = run_simulation(False, hours)
df_toc, starv_toc = run_simulation(True, hours)

p_chaos, p_toc = df_chaos["Прибыль"].iloc[-1], df_toc["Прибыль"].iloc[-1]
diff_p = p_toc - p_chaos
w_chaos, w_toc = df_chaos["WIP"].iloc[-1], df_toc["WIP"].iloc[-1]

# --- КАРТОЧКИ KPI ---
k1, k2, k3 = st.columns(3)
k1.metric("Прибыль БЕЗ Каната (Хаос)", f"{p_chaos:,.0f} ₽".replace(",", " "))
k2.metric("Прибыль С Канатом и Буфером (TOC)", f"{p_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_p:,.0f} ₽".replace(",", " "))
k3.metric("Заморожено в очереди (WIP)", f"{w_toc:.1f} ед.", delta=f"{w_toc - w_chaos:.1f} ед.", delta_color="inverse")

# --- ВКЛАДКИ С ГРАФИКАМИ PLOTLY ---
tab1, tab2, tab3 = st.tabs(["💰 Финансовый результат", "📦 Очереди и заторы (WIP)", "📉 Карта Уилера (SPC)"])

with tab1:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Прибыль"], name="С Канатом и Буфером (TOC)", line=dict(color="#10B981", width=3), fill="tozeroy", fillcolor="rgba(16, 185, 129, 0.08)"))
    fig1.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["Прибыль"], name="Без Каната (Традиционный подход)", line=dict(color="#EF4444", width=2.5, dash="dash")))
    fig1.update_layout(title="Накопленная чистая прибыль (Net Profit, ₽)", template="plotly_white", hovermode="x unified", height=380, margin=dict(l=20, r=20, t=45, b=20))
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["WIP"], name="Очередь без Каната", line=dict(color="#F59E0B", width=2.5), fill="tozeroy", fillcolor="rgba(245, 158, 11, 0.1)"))
    fig2.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["WIP"], name="Очередь с Канатом TOC", line=dict(color="#2563EB", width=3)))
    fig2.update_layout(title="Незавершенное производство в системе (Total WIP, ед.)", template="plotly_white", hovermode="x unified", height=380, margin=dict(l=20, r=20, t=45, b=20))
    st.plotly_chart(fig2, use_container_width=True)

with tab3:
    mean_bn = df_toc["Выход"].mean()
    mr = df_toc["Выход"].diff().abs().mean()
    ucl, lcl = mean_bn + 2.66 * mr, max(0.0, mean_bn - 2.66 * mr)
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Выход"], name="Выход Барабана", line=dict(color="#1E3A8A", width=2)))
    fig3.add_hline(y=ucl, line_dash="dot", line_color="#EF4444", annotation_text="UCL (Верхняя граница)")
    fig3.add_hline(y=mean_bn, line_dash="solid", line_color="#10B981", annotation_text="CL (Средняя)")
    fig3.add_hline(y=lcl, line_dash="dot", line_color="#EF4444", annotation_text="LCL (Нижняя граница)")
    fig3.update_layout(title=f"Контрольная карта Шухарта-Уилера: {bn_name}", template="plotly_white", hovermode="x unified", height=380, margin=dict(l=20, r=20, t=45, b=20))
    st.plotly_chart(fig3, use_container_width=True)

# --- ВЕРДИКТ DMN ---
st.subheader("🧠 Управленческий вердикт (DMN-матрица)")
breakeven = (fixed_opex + rope_cost_per_hour) / throughput_per_unit
avg_out = df_toc["Выход"].mean()

if p_toc < 0:
    st.error(f"🚨 **Убыточная модель:** Убыток за {hours} ч. составил **{p_toc:,.0f} ₽**. Выход Барабана ({avg_out:.1f} ед./ч) ниже точки безубыточности ({breakeven:.1f} ед./ч). Увеличьте мощность «{bn_name}» до **{breakeven*1.15:.1f} ед./ч** или снизьте OPEX до **{avg_out*throughput_per_unit*0.85:,.0f} ₽/ч**.".replace(",", " "))
else:
    st.success(f"✅ **Прибыльная модель:** Чистая прибыль составила **{p_toc:,.0f} ₽** за {hours} ч. (точка безубыточности {breakeven:.1f} ед./ч пройдена).".replace(",", " "))

if bn_idx > 0 and starv_toc > (hours * 0.15):
    st.warning(f"⚠️ **Дефицит буфера:** Барабан простаивал без задач **{starv_toc} ч. из {hours} ч.** Увеличьте защитный буфер до **{bn_cap * 3:.0f} ед.**")

if diff_p > 0:
    st.info(f"💡 **Эффект Каната TOC:** Экономия **{diff_p:,.0f} ₽** за счет снижения замороженного WIP с {w_chaos:.0f} до {w_toc:.0f} ед.".replace(",", " "))
