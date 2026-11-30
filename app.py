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
    <p>Теория ограничений (DBR) • Учет прохода (Throughput Accounting) • Карты Шухарта-Уилера (SPC)</p>
</div>
""", unsafe_allow_html=True)

st.sidebar.markdown("### 🎛️ Панель управления")
with st.sidebar.expander("1. Поток и Буфер TOC", expanded=True):
    num_stages = st.slider("Количество этапов", 2, 12, 5)
    demand = st.number_input("Входящий спрос (заказов/час)", 1.0, 1000.0, 10.0, 1.0)
    buffer_target = st.number_input("Защитный буфер перед Барабаном (ед.)", 0.0, 500.0, 24.0, 2.0)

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
    fg, net_profit, total_holding_loss, lost_bn_units = 0.0, 0.0, 0.0, 0.0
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
        if bn_idx > 0 and flows[bn_idx] < raw_caps[bn_idx]:
            lost_bn_units += (raw_caps[bn_idx] - flows[bn_idx]) * dt
        wips = np.maximum(0.0, wips + (arrivals - flows) * dt)
        for i in range(1, n):
            wips[i] = max(0.0, wips[i] + (flows[i - 1] - flows[i]) * dt)
        fg = max(0.0, fg + flows[-1] * dt)
        shipments = min(demand, fg / dt)
        fg = max(0.0, fg - shipments * dt)
        tot_wip = float(np.sum(wips))
        buf_bn = float(np.sum(wips[:bn_idx + 1]))
        lead_time = pure_cycle_time + (tot_wip / max(0.5, bn_cap))
        holding_cost = tot_wip * holding_cost_rate
        total_holding_loss += holding_cost * dt
        rope_cost = rope_cost_per_hour if use_dbr else 0.0
        net_profit += (shipments * throughput_per_unit - fixed_opex - holding_cost - rope_cost) * dt
        prev_bn_flow = flows[bn_idx]
        history.append({
            "Час": t, "WIP": tot_wip, "Буфер": buf_bn, "Выход": flows[bn_idx],
            "Отгрузки": shipments, "HoldingCost": holding_cost, "Прибыль": net_profit, "LeadTime": lead_time
        })
    return pd.DataFrame(history), total_holding_loss, lost_bn_units
df_chaos, hold_loss_chaos, lost_u_chaos = run_simulation(False, hours)
df_toc, hold_loss_toc, lost_u_toc = run_simulation(True, hours)

p_chaos, p_toc = df_chaos["Прибыль"].iloc[-1], df_toc["Прибыль"].iloc[-1]
diff_p = p_toc - p_chaos
lt_chaos, lt_toc = df_chaos["LeadTime"].iloc[-1], df_toc["LeadTime"].iloc[-1]
wip_toc_end = df_toc["WIP"].iloc[-1]

k1, k2, k3, k4 = st.columns(4)
k1.metric("Прибыль С Канатом (TOC)", f"{p_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_p:,.0f} ₽ к хаосу".replace(",", " "))
k2.metric("Потери на заморозке WIP", f"{hold_loss_toc:,.0f} ₽".replace(",", " "), delta=f"{hold_loss_toc - hold_loss_chaos:,.0f} ₽ экономии".replace(",", " "), delta_color="inverse")
k3.metric("Чистый Cycle Time", f"{pure_cycle_time:.2f} ч.")
k4.metric("Lead Time С Канатом (TOC)", f"{lt_toc:.1f} ч.", delta=f"{lt_toc - lt_chaos:.1f} ч. быстрее".replace(",", " "), delta_color="inverse")

tab1, tab2, tab3 = st.tabs(["💰 Финансовый результат (Net Profit)", "⏱️ Cycle Time vs Lead Time и Буфер", "📉 Карта Уилера (SPC)"])

with tab1:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["Прибыль"], name="С Канатом и Буфером (TOC)", line=dict(color="#10B981", width=3), fill="tozeroy", fillcolor="rgba(16, 185, 129, 0.08)"))
    fig1.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["Прибыль"], name="Без Каната (Хаос)", line=dict(color="#EF4444", width=2.5, dash="dash")))
    fig1.update_layout(title="Накопленная чистая прибыль (Net Profit, ₽)", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15))
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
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
# --- ЦЕЛЕВОЙ ОПТИМИЗАТОР LEAD TIME ---
st.subheader("🎯 Целевой оптимизатор: Как снизить Lead Time без потери чистой прибыли")

current_lt_rounded = round(lt_toc, 1)
min_slider_val = round(pure_cycle_time * 0.5, 2)
max_slider_val = max(round(lt_chaos, 1), round(current_lt_rounded + 2.0, 1))

target_lt = st.slider(
    f"Текущий расчетный Lead Time = {current_lt_rounded:.1f} ч. Сдвиньте ползунок влево для подбора настроек:",
    min_value=min_slider_val,
    max_value=max_slider_val,
    value=min(current_lt_rounded, max_slider_val),
    step=0.1
)

if abs(target_lt - current_lt_rounded) < 0.05:
    st.caption("👈 Ползунок установлен в текущее расчетное значение Lead Time. Передвиньте его влево, чтобы увидеть пошаговый план ускорения потока или расчет потребности в CAPEX.")
elif target_lt > current_lt_rounded:
    st.info(f"ℹ️ Выбран срок (**{target_lt:.1f} ч.**) больше текущего (**{current_lt_rounded:.1f} ч.**). Текущие настройки уже выполняют заказ быстрее.")
else:
    st.markdown(f"**План действий для снижения Lead Time с {current_lt_rounded:.1f} ч. до {target_lt:.1f} ч.:**")
    if target_lt <= pure_cycle_time:
        m_cap1 = f"🚫 **Невозможно без радикального CAPEX (смена технологии):** Желаемый срок (**{target_lt:.2f} ч.**) меньше чистого времени обработки заказа без единой секунды ожидания (**Cycle Time = {pure_cycle_time:.2f} ч.**). "
        m_cap2 = "Никакое сжатие очередей и буферов не поможет — необходимы капитальные инвестиции (CAPEX) в замену оборудования или реинжиниринг технологии этапов."
        st.error(m_cap1 + m_cap2)
    else:
        max_allowed_wip = (target_lt - pure_cycle_time) * bn_cap
        min_safe_buffer = bn_cap * 1.5
        upstream_stages = stages_data[:bn_idx]
        noisy_stages = [s for s in upstream_stages if s["cv"] >= 0.15 or s["dist_type"] == "Степенной закон (Черные лебеди)"]
        if max_allowed_wip >= min_safe_buffer:
            new_buf = max(1.0, max_allowed_wip * 0.85)
            m_org1 = f"✅ **1. Организационное решение (БЕЗ CAPEX — регулировка буфера и Каната):** По закону Литтла для срока **{target_lt:.1f} ч.** суммарное НЗП в системе не должно превышать **{max_allowed_wip:.1f} ед.** (сейчас WIP = **{wip_toc_end:.1f} ед.**, буфер = **{buffer_target:.0f} ед.**). "
            m_org2 = f"**Действие:** Уменьшите «Защитный буфер перед Барабаном» с **{buffer_target:.0f}** до **{new_buf:.0f} ед.** и дождитесь расчистки начального НЗП."
            st.success(m_org1 + m_org2)
            if noisy_stages:
                st_list = ", ".join([f"«{s['name']}» (CV {int(s['cv']*100)}%)" for s in noisy_stages])
                m_spc = f"📉 **2. Защита прибыли от сбоев (SPC-стабилизация без CAPEX):** При сжатии буфера до **{new_buf:.0f} ед.** возрастает риск простоя узкого места. Чтобы не потерять прибыль, снизьте вариабельность (`CV%`) до **10–15%** и устраните «черных лебедей» на этапах: **{st_list}**."
                st.info(m_spc)
        else:
            needed_bn_cap = max(bn_cap * 1.1, max(min_safe_buffer, wip_toc_end * 0.6) / max(0.1, (target_lt - pure_cycle_time)))
            added_profit_pot = (needed_bn_cap - bn_cap) * hours * throughput_per_unit
            m_w1 = f"⚠️ **Невозможно выполнить без CAPEX (требуется расширение узкого места):** Для срока **{target_lt:.1f} ч.** при текущей мощности «{bn_name}» (**{bn_cap:.1f} ед./ч**) допустимое НЗП должно быть не более **{max_allowed_wip:.1f} ед.** "
            m_w2 = f"Это ниже минимально безопасного буфера (**{min_safe_buffer:.1f} ед.**) — сжатие очереди до этого уровня вызовет постоянное голодание Барабана и падение чистой прибыли."
            st.warning(m_w1 + m_w2)
            m_c1 = f"🏗️ **Расчет CAPEX-решения (расширение мощности):** Чтобы достичь **Lead Time = {target_lt:.1f} ч.** и сохранить прибыль, инвестируйте в расширение мощности **«{bn_name}»** с **{bn_cap:.1f}** минимум до **{needed_bn_cap:.1f} ед./ч** (наем специалистов, вторая смена или новое оборудование). "
            m_c2 = f"При наличии спроса это даст потенциал роста Прохода до **+{added_profit_pot:,.0f} ₽** за {hours} ч. (инвестиции оправданы, если CAPEX ниже этой суммы).".replace(",", " ")
            st.info(m_c1 + m_c2)

# --- ВЕРДИКТ DMN ---
st.subheader("🧠 Общий управленческий вердикт (DMN-матрица)")
avg_shipments = df_toc["Отгрузки"].mean()
avg_holding_cost = df_toc["HoldingCost"].mean()
total_hourly_burn = fixed_opex + rope_cost_per_hour + avg_holding_cost
real_breakeven_units = total_hourly_burn / throughput_per_unit

if p_toc < 0:
    max_safe_opex = max(0.0, (avg_shipments * throughput_per_unit - avg_holding_cost - rope_cost_per_hour) * 0.9)
    rec_cap = max(bn_cap * 1.15, real_breakeven_units * 1.1)
    m_e1 = f"🚨 **Убыточная экономика потока:** Чистый убыток за {hours} ч. составил **{p_toc:,.0f} ₽**. "
    m_e2 = f"Для покрытия расходов ({total_hourly_burn:,.0f} ₽/ч) нужен Проход не ниже **{real_breakeven_units:.1f} ед./ч** (факт: **{avg_shipments:.1f} ед./ч**). Увеличьте мощность «{bn_name}» до **{rec_cap:.1f} ед./ч** или снизьте OPEX до **{max_safe_opex:,.0f} ₽/ч**."
    st.error((m_e1 + m_e2).replace(",", " "))
else:
    m_s1 = f"✅ **Прибыльная модель:** Чистая прибыль за {hours} ч. составила **{p_toc:,.0f} ₽** (на **{diff_p:,.0f} ₽** выше, чем при традиционном управлении без Каната TOC)."
    st.success(m_s1.replace(",", " "))
