import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TOC & SPC Stress-Test | Операционная аналитика", page_icon="📈", layout="wide")

st.markdown("""
<style>
    .stApp { background-color: #F4F6F9; color: #1E293B; }
    .hero-banner {
        background: linear-gradient(135deg, #0F172A 0%, #1E3A8A 100%);
        padding: 24px 30px; border-radius: 14px; color: #FFFFFF;
        margin-bottom: 20px; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.15);
    }
    .hero-banner h1 { color: #FFFFFF !important; font-size: 26px !important; margin: 0 0 6px 0 !important; font-weight: 700; }
    .hero-banner p { color: #CBD5E1 !important; font-size: 14px !important; margin: 0 !important; }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF; border: 1px solid #E2E8F0;
        padding: 14px 18px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
    }
    section[data-testid="stSidebar"] { background-color: #FFFFFF; border-right: 1px solid #E2E8F0; }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-banner">
    <h1>📈 Операционный стресс-тест бизнес-процесса</h1>
    <p>Теория ограничений (DBR) • Карты Шухарта-Уилера (SPC) • Анализ Cycle Time vs Lead Time • Учёт начального НЗП</p>
</div>
""", unsafe_allow_html=True)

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
with st.expander("⚙️ Архитектура процесса: мощности, вариабельность и начальное НЗП (WIP)", expanded=True):
    stages_data = []
    h1, h2, h3, h4, h5 = st.columns([2.2, 1.2, 2.0, 1.0, 1.3])
    h1.markdown("**Название этапа**")
    h2.markdown("**Мощность (ед./ч)**")
    h3.markdown("**Модель вариабельности**")
    h4.markdown("**Разброс (CV %)**")
    h5.markdown("**Нач. НЗП перед этапом (ед.)**")
    for i in range(num_stages):
        c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 2.0, 1.0, 1.3])
        def_cap = 8.0 if (i == 2 and num_stages >= 3) else 10.0
        def_name = f"Этап {i+1}" + (" (Узкое место)" if i == 2 else "")
        def_wip = 15.0 if (i == 2 and num_stages >= 3) else 5.0
        name = c1.text_input(f"n_{i}", value=def_name, key=f"name_{i}", label_visibility="collapsed")
        cap = c2.number_input(f"c_{i}", 0.5, 1000.0, def_cap, 0.5, key=f"cap_{i}", label_visibility="collapsed")
        dist = c3.selectbox(f"d_{i}", ["Нормальный шум (SPC)", "Степенной закон (Черные лебеди)"], key=f"dist_{i}", label_visibility="collapsed")
        cv_p = c4.number_input(f"v_{i}", 0, 100, 25, 5, key=f"cv_{i}", label_visibility="collapsed")
        init_wip = c5.number_input(f"w_{i}", 0.0, 10000.0, def_wip, 1.0, key=f"wip_{i}", label_visibility="collapsed")
        stages_data.append({"index": i, "name": name, "capacity": cap, "dist_type": dist, "cv": cv_p / 100.0, "init_wip": init_wip})

bottleneck = min(stages_data, key=lambda x: x["capacity"])
bn_idx, bn_name, bn_cap = bottleneck["index"], bottleneck["name"], bottleneck["capacity"]
pure_cycle_time = sum(1.0 / s["capacity"] for s in stages_data)
total_init_wip = sum(s["init_wip"] for s in stages_data)

st.info(f"🎯 **Барабан TOC:** **{bn_name}** ({bn_cap} ед./ч) • **Начальное НЗП в системе:** **{total_init_wip:.0f} ед.** • **Чистый Cycle Time:** **{pure_cycle_time * 60:.1f} мин**")

def run_simulation(use_dbr: bool, total_hours: int, dt: float = 1.0):
    steps = int(total_hours / dt)
    n = len(stages_data)
    rngs = [np.random.default_rng(111 * (i + 1)) for i in range(n)]
    wips = np.array([s["init_wip"] for s in stages_data], dtype=float)
    fg, net_profit, starv = 0.0, 0.0, 0
    history = []
    prev_bn_flow = bn_cap
    for step in range(steps):
        t = (step + 1) * dt
        cur_buf = float(np.sum(wips[:bn_idx + 1]))
        rope_limit = (prev_bn_flow + max(0.0, buffer_target - cur_buf)) / dt if use_dbr else float('inf')
        arrivals = min(demand, rope_limit) if use_dbr else demand
        flows = np.zeros(n)
        raw_caps = np.zeros(n)
        for i in range(n):
            cap, cv, dtype, rng = stages_data[i]["capacity"], stages_data[i]["cv"], stages_data[i]["dist_type"], rngs[i]
            if dtype == "Нормальный шум (SPC)":
                raw = max(0.0, rng.normal(cap, cap * cv))
            else:
                raw = (cap / (rng.pareto(1.5) + 2.0)) if rng.random() < (cv * 0.25) else max(0.0, rng.normal(cap, cap * cv * 0.5))
            raw_caps[i] = raw
            flows[i] = min(raw, wips[i] / dt)
        # Истинное голодание Барабана: когда его реальный выход оказался ниже его доступной мощности из-за нехватки WIP
        if bn_idx > 0 and flows[bn_idx] < (raw_caps[bn_idx] - 0.1):
            starv += 1
        wips = max(0.0, wips + (arrivals - flows) * dt)
        for i in range(1, n):
            wips[i] = max(0.0, wips[i] + (flows[i - 1] - flows[i]) * dt)
        fg = max(0.0, fg + flows[-1] * dt)
        shipments = min(demand, fg / dt)
        fg = max(0.0, fg - shipments * dt)
        tot_wip = float(np.sum(wips))
        buf_bn = float(np.sum(wips[:bn_idx + 1]))
        lead_time = pure_cycle_time + (tot_wip / max(0.5, bn_cap))
        holding_cost = tot_wip * holding_cost_rate
        rope_cost = rope_cost_per_hour if use_dbr else 0.0
        net_profit += (shipments * throughput_per_unit - fixed_opex - holding_cost - rope_cost) * dt
        prev_bn_flow = flows[bn_idx]
        history.append({
            "Час": t, "WIP": tot_wip, "Буфер": buf_bn, "Выход": flows[bn_idx],
            "Отгрузки": shipments, "HoldingCost": holding_cost, "Прибыль": net_profit, "LeadTime": lead_time
        })
    return pd.DataFrame(history), starv
df_chaos, starv_chaos = run_simulation(False, hours)
df_toc, starv_toc = run_simulation(True, hours)

p_chaos, p_toc = df_chaos["Прибыль"].iloc[-1], df_toc["Прибыль"].iloc[-1]
diff_p = p_toc - p_chaos
lt_chaos, lt_toc = df_chaos["LeadTime"].iloc[-1], df_toc["LeadTime"].iloc[-1]
flow_eff = (pure_cycle_time / lt_toc) * 100.0

k1, k2, k3, k4 = st.columns(4)
k1.metric("Прибыль С Канатом (TOC)", f"{p_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_p:,.0f} ₽ к хаосу".replace(",", " "))
k2.metric("Чистый Cycle Time", f"{pure_cycle_time:.2f} ч.", help="Чистое время обработки заказа без единой минуты ожидания в очереди.")
k3.metric("Lead Time С Канатом (TOC)", f"{lt_toc:.1f} ч.", delta=f"{lt_toc - lt_chaos:.1f} ч. к хаосу", delta_color="inverse", help="Полное время выполнения заказа с учетом ожидания в очередях.")
k4.metric("Эффективность потока", f"{flow_eff:.1f} %", help="Доля чистого времени работы (Cycle Time) в общем времени выполнения заказа (Lead Time).")

tab1, tab2, tab3 = st.tabs(["⏱️ Cycle Time vs Lead Time и Очереди", "💰 Финансовый результат (Net Profit)", "📉 Карта Уилера (SPC)"])

with tab1:
    c_left, c_right = st.columns(2)
    with c_left:
        fig_lt = go.Figure()
        fig_lt.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["LeadTime"], name="Lead Time БЕЗ Каната (Хаос)", line=dict(color="#EF4444", width=2.5, dash="dash")))
        fig_lt.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["LeadTime"], name="Lead Time С Канатом (TOC)", line=dict(color="#2563EB", width=3), fill="tozeroy", fillcolor="rgba(37, 99, 235, 0.08)"))
        fig_lt.add_hline(y=pure_cycle_time, line_dash="solid", line_color="#10B981", annotation_text=f"Чистый Cycle Time ({pure_cycle_time:.2f} ч.)")
        fig_lt.update_layout(title="Сравнение Lead Time и Cycle Time (часы)", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15), legend=dict(orientation="h", y=1.02))
        st.plotly_chart(fig_lt, use_container_width=True)
    with c_right:
        fig_buf = go.Figure()
        fig_buf.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["WIP"], name="Общая очередь WIP (Без Каната)", line=dict(color="#F59E0B", width=2.5)))
        fig_buf.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Буфер"], name="Буфер перед Барабаном (TOC)", line=dict(color="#0D9488", width=3), fill="tozeroy", fillcolor="rgba(13, 148, 136, 0.1)"))
        fig_buf.add_hline(y=buffer_target, line_dash="dash", line_color="#EF4444", annotation_text=f"Цель буфера ({buffer_target:.0f} ед.)")
        fig_buf.update_layout(title="Очереди WIP и Защитный буфер (ед.)", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15), legend=dict(orientation="h", y=1.02))
        st.plotly_chart(fig_buf, use_container_width=True)

with tab2:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Прибыль"], name="С Канатом и Буфером (TOC)", line=dict(color="#10B981", width=3), fill="tozeroy", fillcolor="rgba(16, 185, 129, 0.08)"))
    fig1.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["Прибыль"], name="Без Каната (Хаос)", line=dict(color="#EF4444", width=2.5, dash="dash")))
    fig1.update_layout(title="Накопленная чистая прибыль (Net Profit, ₽)", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15))
    st.plotly_chart(fig1, use_container_width=True)

with tab3:
    mean_bn = df_toc["Выход"].mean()
    mr = df_toc["Выход"].diff().abs().mean()
    ucl, lcl = mean_bn + 2.66 * mr, max(0.0, mean_bn - 2.66 * mr)
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Выход"], name="Выход Барабана", line=dict(color="#1E3A8A", width=2)))
    fig3.add_hline(y=ucl, line_dash="dot", line_color="#EF4444", annotation_text="UCL")
    fig3.add_hline(y=mean_bn, line_dash="solid", line_color="#10B981", annotation_text="CL")
    fig3.add_hline(y=lcl, line_dash="dot", line_color="#EF4444", annotation_text="LCL")
    fig3.update_layout(title=f"Контрольная карта Шухарта-Уилера: {bn_name}", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15))
    st.plotly_chart(fig3, use_container_width=True)

# --- ВЕРДИКТ DMN ---
st.subheader("🧠 Управленческий вердикт (DMN-матрица)")
avg_shipments = df_toc["Отгрузки"].mean()
avg_holding_cost = df_toc["HoldingCost"].mean()
total_hourly_burn = fixed_opex + rope_cost_per_hour + avg_holding_cost
real_breakeven_units = total_hourly_burn / throughput_per_unit
init_before_bn = sum(s["init_wip"] for s in stages_data[:bn_idx + 1])

if init_before_bn > buffer_target:
    st.warning(f"🧹 **Режим расчистки завалов (DMN-Правило №0):** На старте перед узким местом скопилось **{init_before_bn:.0f} ед.** НЗП при целевом буфере **{buffer_target:.0f} ед.** Затраты на заморозку этого завала съедают в среднем **{avg_holding_cost:,.0f} ₽/час** дополнительно к OPEX. Канат TOC заблокировал запуск новых заказов на 1-й этап до рассасывания очереди.".replace(",", " "))

st.info(f"⏱️ **Анализ времени потока (Cycle Time vs Lead Time):** Чистое время работы над заказом составляет **{pure_cycle_time:.2f} ч.**, но при хаотичном запуске без Каната клиент ждет заказ **{lt_chaos:.1f} ч.** Внедрение Каната TOC сокращает Lead Time до **{lt_toc:.1f} ч.** при том же оборудовании и людях.")

if p_toc < 0:
    max_safe_opex = max(0.0, (avg_shipments * throughput_per_unit - avg_holding_cost - rope_cost_per_hour) * 0.9)
    rec_cap = max(bn_cap * 1.15, real_breakeven_units * 1.1)
    st.error(
        f"🚨 **Убыточная модель (DMN-Правило №1):** Убыток за {hours} ч. составил **{p_toc:,.0f} ₽**. "
        f"Совокупные расходы (OPEX {fixed_opex:,.0f} ₽/ч + Канат {rope_cost_per_hour:,.0f} ₽/ч + заморозка НЗП {avg_holding_cost:,.0f} ₽/ч = **{total_hourly_burn:,.0f} ₽/ч**) требуют отгрузок не менее **{real_breakeven_units:.1f} ед./ч** (факт отгрузок: **{avg_shipments:.1f} ед./ч**). "
        f"Решение: увеличьте мощность «{bn_name}» до **{rec_cap:.1f} ед./ч**, либо сократите OPEX до **{max_safe_opex:,.0f} ₽/ч**, либо ускорьте расчистку начального НЗП.".replace(",", " ")
    )
else:
    st.success(f"✅ **Прибыльная модель (DMN-Правило №1):** Чистая прибыль составила **{p_toc:,.0f} ₽** за {hours} ч. (фактические отгрузки {avg_shipments:.1f} ед./ч превысили полную точку безубыточности {real_breakeven_units:.1f} ед./ч).".replace(",", " "))

if bn_idx > 0 and starv_toc > (hours * 0.15):
    rec_buffer = max(bn_cap * 3.0, buffer_target * 1.35)
    st.warning(f"⚠️ **Дефицит буфера (DMN-Правило №2):** Барабан простаивал из-за нехватки задач **{starv_toc} ч. из {hours} ч.** Из-за высокой вариабельности на 1–2 этапах текущего буфера ({buffer_target:.0f} ед.) недостаточно — увеличьте его до **{rec_buffer:.0f} ед.** или снизьте разброс (CV%) на ранних этапах.")
