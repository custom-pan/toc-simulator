import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TOC & SPC Stress-Test | Операционная аналитика", page_icon="📈", layout="wide")

def fmt_hm(hours_val: float) -> str:
    sign = "-" if hours_val < 0 else ""
    total_mins = int(round(abs(hours_val) * 60))
    h = total_mins // 60
    m = total_mins % 60
    if h == 0:
        return f"{sign}{m} мин"
    return f"{sign}{h} ч {m:02d} мин"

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

PRESETS = {
    "1. Мелкосерийное производство (Цеха)": {
        "demand": 9.0, "buffer": 20.0, "margin": 3500.0, "opex": 15000.0, "hold": 80.0, "rope": 300.0,
        "stages": [
            ("Замеры и раскрой", 10.0, "Нормальный шум (SPC)", 20, 6.0),
            ("Подготовка деталей", 10.0, "Нормальный шум (SPC)", 25, 6.0),
            ("Сборка и покраска", 7.0, "Нормальный шум (SPC)", 25, 18.0),
            ("Контроль ОТК", 10.0, "Нормальный шум (SPC)", 15, 4.0),
            ("Доставка и монтаж", 9.0, "Нормальный шум (SPC)", 25, 4.0),
        ]
    },
    "2. B2B-продажи и сложные услуги": {
        "demand": 10.0, "buffer": 22.0, "margin": 5000.0, "opex": 20000.0, "hold": 100.0, "rope": 400.0,
        "stages": [
            ("Квалификация лида", 12.0, "Нормальный шум (SPC)", 25, 8.0),
            ("Подготовка КП и сметы", 10.0, "Нормальный шум (SPC)", 30, 8.0),
            ("Согласование договора", 7.0, "Нормальный шум (SPC)", 35, 16.0),
            ("Выставление счета", 12.0, "Нормальный шум (SPC)", 15, 4.0),
            ("Закрытие акта", 12.0, "Нормальный шум (SPC)", 15, 4.0),
        ]
    },
    "3. Автосервис (СТО) и ремонт": {
        "demand": 5.0, "buffer": 12.0, "margin": 4000.0, "opex": 10000.0, "hold": 90.0, "rope": 250.0,
        "stages": [
            ("Приемка и диагностика", 6.0, "Нормальный шум (SPC)", 20, 4.0),
            ("Подбор и заказ запчастей", 6.0, "Степенной закон (Черные лебеди)", 35, 5.0),
            ("Пост моториста / подъемник", 4.0, "Нормальный шум (SPC)", 25, 12.0),
            ("Тест-драйв и проверка", 6.0, "Нормальный шум (SPC)", 15, 3.0),
            ("Выдача авто и оплата", 7.0, "Нормальный шум (SPC)", 15, 3.0),
        ]
    },
    "4. Селлер маркетплейсов и фулфилмент": {
        "demand": 12.0, "buffer": 28.0, "margin": 800.0, "opex": 5000.0, "hold": 25.0, "rope": 150.0,
        "stages": [
            ("Приемка и проверка", 15.0, "Нормальный шум (SPC)", 15, 10.0),
            ("Упаковка и стикеровка", 14.0, "Нормальный шум (SPC)", 20, 10.0),
            ("Отгрузка на склад МП", 9.0, "Степенной закон (Черные лебеди)", 30, 22.0),
            ("Доставка до ПВЗ", 12.0, "Нормальный шум (SPC)", 20, 8.0),
            ("Выкуп и выплата", 12.0, "Нормальный шум (SPC)", 20, 8.0),
        ]
    },
    "5. ИТ-разработка и внедрение (вкл. ИИ)": {
        "demand": 6.0, "buffer": 12.0, "margin": 6000.0, "opex": 14000.0, "hold": 120.0, "rope": 350.0,
        "stages": [
            ("Сбор требований", 8.0, "Нормальный шум (SPC)", 20, 6.0),
            ("Проектирование и код", 7.0, "Нормальный шум (SPC)", 30, 6.0),
            ("Ревью и QA-тест", 4.0, "Степенной закон (Черные лебеди)", 30, 14.0),
            ("Выкатка в прод", 8.0, "Нормальный шум (SPC)", 15, 3.0),
            ("Мониторинг SLA", 9.0, "Нормальный шум (SPC)", 15, 3.0),
        ]
    }
}

st.sidebar.markdown("### 🎛️ Панель управления")
selected_preset = st.sidebar.selectbox("🏢 Отраслевой шаблон бизнеса", list(PRESETS.keys()))
p_data = PRESETS[selected_preset]

with st.sidebar.expander("1. Поток, Партии и Буфер TOC", expanded=True):
    transfer_mode = st.radio(
        "Режим передачи между этапами:",
        ["Часовыми партиями (DT = 1 ч.)", "Поштучный поток (Динамический DT)"],
        index=0,
        help="При поштучном потоке шаг интегрирования DT вычисляется автоматически как 1 / max(Мощность этапов), чтобы каждая единица передавалась дальше сразу после обработки."
    )
    is_one_piece = (transfer_mode == "Поштучный поток (Динамический DT)")
    num_stages = st.slider("Количество этапов", 2, 12, len(p_data["stages"]), key=f"ns_{selected_preset}")
    demand = st.number_input("Входящий спрос (заказов/час)", 1.0, 1000.0, p_data["demand"], 1.0, key=f"dem_{selected_preset}")
    buffer_target = st.number_input("Защитный буфер перед Барабаном (ед.)", 0.0, 500.0, p_data["buffer"], 2.0, key=f"buf_{selected_preset}")

with st.sidebar.expander("2. Экономика (Throughput Accounting)", expanded=True):
    throughput_per_unit = st.number_input("Проход / маржа с 1 заказа (₽)", 10.0, 1000000.0, p_data["margin"], 100.0, key=f"mar_{selected_preset}")
    fixed_opex = st.number_input("Постоянные расходы OPEX (₽/час)", 0.0, 1000000.0, p_data["opex"], 500.0, key=f"opx_{selected_preset}")
    holding_cost_rate = st.number_input("Стоимость заморозки 1 ед. в WIP (₽/час)", 0.0, 50000.0, p_data["hold"], 10.0, key=f"hld_{selected_preset}")
    rope_cost_per_hour = st.number_input("Затраты на Канат TOC (₽/час)", 0.0, 50000.0, p_data["rope"], 50.0, key=f"rop_{selected_preset}")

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
    dist_opts = ["Нормальный шум (SPC)", "Степенной закон (Черные лебеди)"]
    for i in range(num_stages):
        c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 2.0, 1.0, 1.3])
        if i < len(p_data["stages"]):
            def_name, def_cap, def_dist, def_cv, def_wip = p_data["stages"][i]
        else:
            def_name, def_cap, def_dist, def_cv, def_wip = f"Этап {i+1}", 10.0, "Нормальный шум (SPC)", 20, 5.0
        name = c1.text_input(f"n_{i}", value=def_name, key=f"name_{selected_preset}_{i}", label_visibility="collapsed")
        cap = c2.number_input(f"c_{i}", 0.5, 1000.0, def_cap, 0.5, key=f"cap_{selected_preset}_{i}", label_visibility="collapsed")
        dist = c3.selectbox(f"d_{i}", dist_opts, index=dist_opts.index(def_dist), key=f"dist_{selected_preset}_{i}", label_visibility="collapsed")
        cv_p = c4.number_input(f"v_{i}", 0, 100, def_cv, 5, key=f"cv_{selected_preset}_{i}", label_visibility="collapsed")
        init_wip = c5.number_input(f"w_{i}", 0.0, 10000.0, def_wip, 1.0, key=f"wip_{selected_preset}_{i}", label_visibility="collapsed")
        stages_data.append({"index": i, "name": name, "capacity": cap, "dist_type": dist, "cv": cv_p / 100.0, "init_wip": init_wip})

bottleneck = min(stages_data, key=lambda x: x["capacity"])
bn_idx, bn_name, bn_cap = bottleneck["index"], bottleneck["name"], bottleneck["capacity"]
max_stage_cap = max(s["capacity"] for s in stages_data)

# Динамическое вычисление числа шагов в часе на основе самой высокой мощности этапа (1 ед. за шаг DT)
dyn_sub_steps = min(200, max(1, int(np.ceil(max_stage_cap)))) if is_one_piece else 1
dyn_dt = 1.0 / dyn_sub_steps

pure_cycle_time = sum(1.0 / s["capacity"] for s in stages_data)
total_init_wip = sum(s["init_wip"] for s in stages_data)
mode_label = f"Поштучный поток (DT = {dyn_dt * 60:.1f} мин, {dyn_sub_steps} шаг./ч)" if is_one_piece else "Часовые партии (DT = 1 ч.)"

st.info(f"🎯 **Барабан TOC:** **{bn_name}** ({bn_cap} ед./ч) • **Режим:** **{mode_label}** • **Начальное НЗП:** **{total_init_wip:.0f} ед.** • **Чистый Cycle Time:** **{fmt_hm(pure_cycle_time)}**")

def run_simulation(use_dbr: bool, total_hours: int, sub_steps: int):
    dt = 1.0 / sub_steps
    n = len(stages_data)
    rngs = [np.random.default_rng(111 * (i + 1)) for i in range(n)]
    wips = np.array([s["init_wip"] for s in stages_data], dtype=float)
    fg, net_profit, total_holding_loss, lost_bn_units = 0.0, 0.0, 0.0, 0.0
    history = []
    prev_bn_rate = bn_cap
    
    for hr in range(total_hours):
        hourly_raw_caps = np.zeros(n)
        for i in range(n):
            cap, cv, dtype, rng = stages_data[i]["capacity"], stages_data[i]["cv"], stages_data[i]["dist_type"], rngs[i]
            if dtype == "Нормальный шум (SPC)":
                hourly_raw_caps[i] = max(0.0, rng.normal(cap, cap * cv))
            else:
                hourly_raw_caps[i] = (cap / (rng.pareto(1.5) + 2.0)) if rng.random() < (cv * 0.25) else max(0.0, rng.normal(cap, cap * cv * 0.5))
        
        hr_bn_out = 0.0
        hr_shipments = 0.0
        hr_holding = 0.0
        
        for _ in range(sub_steps):
            cur_buf = float(np.sum(wips[:bn_idx + 1]))
            rope_rate = (prev_bn_rate + max(0.0, buffer_target - cur_buf)) if use_dbr else float('inf')
            arrivals_rate = min(demand, rope_rate) if use_dbr else demand
            
            flows_rate = np.zeros(n)
            for i in range(n):
                flows_rate[i] = min(hourly_raw_caps[i], wips[i] / dt)
                
            if bn_idx > 0 and flows_rate[bn_idx] < hourly_raw_caps[bn_idx]:
                lost_bn_units += (hourly_raw_caps[bn_idx] - flows_rate[bn_idx]) * dt
                
            wips = np.maximum(0.0, wips + (arrivals_rate - flows_rate) * dt)
            for i in range(1, n):
                wips[i] = max(0.0, wips[i] + (flows_rate[i - 1] - flows_rate[i]) * dt)
                
            fg = max(0.0, fg + flows_rate[-1] * dt)
            ship_rate = min(demand, fg / dt)
            fg = max(0.0, fg - ship_rate * dt)
            
            tot_wip = float(np.sum(wips))
            holding_cost = tot_wip * holding_cost_rate
            total_holding_loss += holding_cost * dt
            rope_cost = rope_cost_per_hour if use_dbr else 0.0
            net_profit += (ship_rate * throughput_per_unit - fixed_opex - holding_cost - rope_cost) * dt
            
            prev_bn_rate = flows_rate[bn_idx]
            hr_bn_out += flows_rate[bn_idx] * dt
            hr_shipments += ship_rate * dt
            hr_holding += holding_cost * dt
            
        tot_wip_end = float(np.sum(wips))
        buf_bn_end = float(np.sum(wips[:bn_idx + 1]))
        lead_time = pure_cycle_time + (tot_wip_end / max(0.5, bn_cap))
        
        history.append({
            "Час": hr + 1, "WIP": tot_wip_end, "Буфер": buf_bn_end, "Выход": hr_bn_out,
            "Отгрузки": hr_shipments, "HoldingCost": hr_holding, "Прибыль": net_profit, "LeadTime": lead_time
        })
    return pd.DataFrame(history), total_holding_loss, lost_bn_units
df_chaos, hold_loss_chaos, lost_u_chaos = run_simulation(False, hours, dyn_sub_steps)
df_toc, hold_loss_toc, lost_u_toc = run_simulation(True, hours, dyn_sub_steps)

p_chaos, p_toc = df_chaos["Прибыль"].iloc[-1], df_toc["Прибыль"].iloc[-1]
diff_p = p_toc - p_chaos
lt_chaos, lt_toc = df_chaos["LeadTime"].iloc[-1], df_toc["LeadTime"].iloc[-1]
diff_lt = lt_toc - lt_chaos

k1, k2, k3, k4 = st.columns(4)
k1.metric("Прибыль С Канатом (TOC)", f"{p_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_p:,.0f} ₽ к хаосу".replace(",", " "))
k2.metric("Потери на заморозке WIP", f"{hold_loss_toc:,.0f} ₽".replace(",", " "), delta=f"{hold_loss_toc - hold_loss_chaos:,.0f} ₽ экономии".replace(",", " "), delta_color="inverse", help="Прямые денежные потери на хранение и заморозку оборотного капитала в НЗП.")
k3.metric("Чистый Cycle Time", fmt_hm(pure_cycle_time), help="Минимальное время обработки заказа без единой минуты ожидания в очередях.")
k4.metric("Lead Time С Канатом (TOC)", fmt_hm(lt_toc), delta=f"{fmt_hm(diff_lt)} быстрее", delta_color="inverse", help="Полное время выполнения заказа от запуска до отгрузки клиенту.")

tab1, tab2, tab3, tab4 = st.tabs([
    "💰 Финансовый результат (Net Profit)",
    "⏱️ Cycle Time vs Lead Time и Буфер",
    "📉 Карта Уилера (SPC)",
    "ℹ️ О модели и границы применимости"
])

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
        fig_lt.add_hline(y=pure_cycle_time, line_dash="solid", line_color="#10B981", annotation_text=f"Чистый Cycle Time ({fmt_hm(pure_cycle_time)})")
        fig_lt.update_layout(title="Сравнение Lead Time и Cycle Time (часы)", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15), legend=dict(orientation="h", y=1.02))
        st.plotly_chart(fig_lt, use_container_width=True)
    with c_right:
        fig_buf = go.Figure()
        fig_buf.add_trace(go.Scatter(x=df_chaos["Час"], y=df_chaos["WIP"], name="Общая очередь WIP (Без Каната)", line=dict(color="#F59E0B", width=2.5)))
        fig_buf.add_trace(go.Scatter(x=df_toc["Час"], y=df_toc["WIP"], name="Общая очередь WIP (С Канатом)", line=dict(color="#2563EB", width=2.5, dash="dot")))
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

with tab4:
    col_about1, col_about2 = st.columns(2)
    with col_about1:
        st.markdown("### ✅ Где модель дает максимальный эффект")
        st.markdown(
            "- **Потоковые производства и цеха:** мебель, металлообработка, упаковка, швейные цеха (поиск заторов, расчет буферов, снижение заморозки оборотного капитала).\n"
            "- **B2B-продажи и сложные услуги:** проектные бюро, агентства, интеграторы (доказательство того, почему ускорение лидогенерации без расширения этапа согласования/исполнения не увеличивает прибыль).\n"
            "- **Автосервисы (СТО) и ремонт:** баланс между загрузкой подъемников, ожиданием запчастей («черными лебедями») и сроком выдачи авто.\n"
            "- **Селлеры маркетплейсов и фулфилмент:** защита от срывов отгрузок и затоваривания складов.\n"
            "- **ИТ-разработка и внедрение ИИ-агентов:** обоснование WIP-лимитов (метод Канбан / DBR) для сокращения Lead Time."
        )
    with col_about2:
        st.markdown("### ⚠️ Объективные ограничения модели")
        st.markdown(
            "1. **Линейная последовательность этапов:** моделируется прямой поток (Этап 1 → Этап N) без сложных параллельных сборок и петель возврата брака.\n"
            "2. **Одно главное ограничение (Барабан):** алгоритм фиксирует одно узкое место с минимальной мощностью. При двух равных по мощности нестабильных этапах в реальности возникает «блуждающее» ограничение.\n"
            "3. **Только повторяющиеся потоки:** модель не предназначена для уникальных разовых мегапроектов (строительство моста, НИОКР), где применяется метод критической цепи (CCPM).\n"
            "4. **Однородность потока заказов:** используется усредненный проход (маржа) и такт на единицу продукции; разнородные продуктовые линейки следует тестировать раздельно.\n"
            "5. **Стационарность спроса:** внутри одного прогона средний спрос (Demand) считается постоянным, а колебания моделируются через шум SPC и степенные выбросы."
        )

# --- ВЕРДИКТ DMN (СТРОГО С ПОЗИЦИИ МАКСИМИЗАЦИИ ЧИСТОЙ ПРИБЫЛИ И ПРОХОДА) ---
st.subheader("🧠 Управленческий вердикт (DMN-матрица)")
avg_shipments = df_toc["Отгрузки"].mean()
avg_holding_cost = df_toc["HoldingCost"].mean()
total_hourly_burn = fixed_opex + rope_cost_per_hour + avg_holding_cost
real_breakeven_units = total_hourly_burn / throughput_per_unit
lost_throughput_rub = lost_u_toc * throughput_per_unit
init_before_bn = sum(s["init_wip"] for s in stages_data[:bn_idx + 1])

if p_toc < 0:
    max_safe_opex = max(0.0, (avg_shipments * throughput_per_unit - avg_holding_cost - rope_cost_per_hour) * 0.9)
    rec_cap = max(bn_cap * 1.15, real_breakeven_units * 1.1)
    m1 = f"🚨 **Убыточная экономика потока (DMN-Правило №1):** Чистый убыток за {hours} ч. составил **{p_toc:,.0f} ₽**. "
    m2 = f"Для покрытия OPEX ({fixed_opex:,.0f} ₽/ч), Каната ({rope_cost_per_hour:,.0f} ₽/ч) и заморозки НЗП ({avg_holding_cost:,.0f} ₽/ч) нужен Проход не ниже **{real_breakeven_units:.1f} ед./ч** (факт: **{avg_shipments:.1f} ед./ч**). "
    m3 = f"Рычаг роста прибыли: расширьте узкое место «{bn_name}» до **{rec_cap:.1f} ед./ч** или снизьте OPEX до **{max_safe_opex:,.0f} ₽/ч**."
    st.error((m1 + m2 + m3).replace(",", " "))
else:
    m_ok = f"✅ **Прибыльная модель (DMN-Правило №1):** Чистая прибыль за {hours} ч. составила **{p_toc:,.0f} ₽** (на **{diff_p:,.0f} ₽** выше, чем при управлении без Каната TOC за счет сокращения потерь на заморозке НЗП на **{hold_loss_chaos - hold_loss_toc:,.0f} ₽**)."
    st.success(m_ok.replace(",", " "))

if bn_idx > 0 and lost_throughput_rub > (rope_cost_per_hour * hours * 0.5) and lost_u_toc > (bn_cap * hours * 0.08):
    added_buffer_cost = (bn_cap * 0.5) * holding_cost_rate * hours
    if lost_throughput_rub > added_buffer_cost:
        m_b1 = f"💰 **Точка роста Прохода (DMN-Правило №2 — Недобор прибыли на Барабане):** Из-за нехватки буфера перед «{bn_name}» система потеряла **{lost_u_toc:.1f} ед.** Прохода на сумму **{lost_throughput_rub:,.0f} ₽**. "
        m_b2 = f"Увеличение буфера до **{buffer_target + bn_cap * 0.5:.0f} ед.** обойдется в **{added_buffer_cost:,.0f} ₽** на хранение, но принесет до **{lost_throughput_rub - added_buffer_cost:,.0f} ₽** чистой дополнительной прибыли."
        st.warning((m_b1 + m_b2).replace(",", " "))

if init_before_bn > buffer_target:
    m_w1 = f"🧹 **Разморозка оборотного капитала (DMN-Правило №3):** Избыточное начальное НЗП (**{init_before_bn:.0f} ед.** при целевом буфере **{buffer_target:.0f} ед.**) съело **{hold_loss_toc:,.0f} ₽** на хранении. "
    m_w2 = f"Канат TOC остановил прием лишних заказов до расчистки завала, вернув деньги в оборот и сократив Lead Time с **{fmt_hm(lt_chaos)}** до **{fmt_hm(lt_toc)}**."
    st.info((m_w1 + m_w2).replace(",", " "))
