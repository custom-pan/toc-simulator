import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(page_title="Стресс-тест бизнес-процесса (TOC + SPC)", layout="wide")

st.title("📊 Стресс-тест бизнес-процесса: TOC + SPC + Системная динамика")
st.markdown("Имитационная модель 5-этапного процесса. Сравнение традиционного управления («по средним») и управления по Теории ограничений (Барабан-Буфер-Канат).")

# --- БОКОВАЯ ПАНЕЛЬ ВВОДА ---
st.sidebar.header("1. Параметры потока и мощностей")
avg_capacity = st.sidebar.number_input("Мощность обычных этапов T1, T2, T4, T5 (ед./час)", min_value=1.0, value=10.0, step=1.0)
a_toc = st.sidebar.number_input("Мощность узкого места T3 — Барабана (ед./час)", min_value=1.0, value=8.0, step=0.5)
demand = st.sidebar.number_input("Входящий спрос Demand (ед./час)", min_value=1.0, value=10.0, step=1.0)

st.sidebar.header("2. Вариабельность (SPC Уилера)")
chaos_level = st.sidebar.selectbox(
    "Уровень нестабильности процесса:",
    ["Низкий (отлаженный процесс, ±10%)", "Средний (типичный бизнес, ±30%)", "Высокий (шторм / тяжелые хвосты, ±50%)"],
    index=1
)
cv_map = {
    "Низкий (отлаженный процесс, ±10%)": 0.10,
    "Средний (типичный бизнес, ±30%)": 0.30,
    "Высокий (шторм / тяжелые хвосты, ±50%)": 0.50
}
cv = cv_map[chaos_level]
s_4 = avg_capacity * cv
s_toc = a_toc * cv

st.sidebar.header("3. Деньги (Учет прохода по TOC)")
throughput_per_unit = st.sidebar.number_input("Проход (маржа) с 1 единицы (руб.)", min_value=10.0, value=1500.0, step=100.0)
fixed_opex = st.sidebar.number_input("Постоянные расходы OPEX в час (руб./час)", min_value=0.0, value=8000.0, step=500.0)
holding_cost_rate = st.sidebar.number_input("Стоимость заморозки 1 ед. в WIP (руб./час)", min_value=0.0, value=50.0, step=10.0)
rope_cost_per_hour = st.sidebar.number_input("Затраты на поддержание Каната TOC (руб./час)", min_value=0.0, value=300.0, step=50.0)

st.sidebar.header("4. Горизонт и доступ")
access_key = st.sidebar.text_input("Ключ доступа (для 1000 часов)", type="password")
if access_key == "START2026":
    st.sidebar.success("Полный доступ активен (1000 часов)")
    hours = st.sidebar.slider("Горизонт моделирования (часов)", min_value=40, max_value=1000, value=400, step=20)
else:
    st.sidebar.info("Бесплатный демо-режим: 40 часов (1 рабочая неделя). Для 1000 часов введите ключ.")
    hours = 40

# --- ФУНКЦИЯ СИМУЛЯЦИИ (ТОЧНЫЙ ПЕРЕНОС ИЗ iThink) ---
def run_simulation(use_rope: bool, total_hours: int, dt: float = 1.0):
    steps = int(total_hours / dt)
    
    # Генераторы с фиксированными зернами (111, 222, 333, 444, 555) как в вашей модели iThink
    rng1 = np.random.default_rng(111)
    rng2 = np.random.default_rng(222)
    rng3 = np.random.default_rng(333)
    rng4 = np.random.default_rng(444)
    rng5 = np.random.default_rng(555)
    
    # Накопители (Stocks)
    wip1, wip2, wip3, wip4 = 0.0, 0.0, 0.0, 0.0
    fg = 0.0
    net_profit = 0.0
    
    history = []
    prev_flow_t3 = a_toc  # начальное значение для Каната
    
    for step in range(steps):
        t = (step + 1) * dt
        
        # Расчет Каната (Rope_2 = Flow_T3_6 / DT)
        rope_2 = (prev_flow_t3 / dt) if use_rope else 0.0
        
        # Потоки (Flows) с учетом нормального распределения и неотрицательности MAX(0, NORMAL(...))
        raw_t1 = max(0.0, rng1.normal(avg_capacity, s_4))
        raw_t2 = max(0.0, rng2.normal(avg_capacity, s_4))
        raw_t3 = max(0.0, rng3.normal(a_toc, s_toc))
        raw_t4 = max(0.0, rng4.normal(avg_capacity, s_4))
        raw_t5 = max(0.0, rng5.normal(avg_capacity, s_4))
        
        # Уравнения потоков из вашей модели
        if use_rope and rope_2 > 0:
            flow_t1 = min(raw_t1, rope_2)
            flow_t2 = min(raw_t2, wip1 / dt, rope_2)
        else:
            flow_t1 = raw_t1
            flow_t2 = min(raw_t2, wip1 / dt)
            
        flow_t3 = min(raw_t3, wip2 / dt)
        flow_t4 = min(raw_t4, wip3 / dt)
        flow_t5 = min(raw_t5, wip4 / dt)
        shipments = min(demand, fg / dt)
        
        # Обновление накопителей (метод Эйлера)
        wip1 = max(0.0, wip1 + (flow_t1 - flow_t2) * dt)
        wip2 = max(0.0, wip2 + (flow_t2 - flow_t3) * dt)
        wip3 = max(0.0, wip3 + (flow_t3 - flow_t4) * dt)
        wip4 = max(0.0, wip4 + (flow_t4 - flow_t5) * dt)
        fg = max(0.0, fg + (flow_t5 - shipments) * dt)
        
        total_wip = wip1 + wip2 + wip3 + wip4
        
        # Финансовый контур
        hourly_throughput = shipments * throughput_per_unit
        hourly_holding = total_wip * holding_cost_rate
        hourly_rope_cost = rope_cost_per_hour if use_rope else 0.0
        
        net_profit += (hourly_throughput - fixed_opex - hourly_holding - hourly_rope_cost) * dt
        prev_flow_t3 = flow_t3
        
        history.append({
            "Час": t,
            "Total WIP (ед.)": total_wip,
            "Очередь перед узким местом WIP2": wip2,
            "Выход узкого места T3": flow_t3,
            "Чистая прибыль (руб.)": net_profit
        })
        
    return pd.DataFrame(history)

# --- ЗАПУСК ДВУХ СЦЕНАРИЕВ ---
df_chaos = run_simulation(use_rope=False, total_hours=hours)
df_toc = run_simulation(use_rope=True, total_hours=hours)

# --- ВЫВОД МЕТРИК ---
profit_chaos = df_chaos["Чистая прибыль (руб.)"].iloc[-1]
profit_toc = df_toc["Чистая прибыль (руб.)"].iloc[-1]
diff_profit = profit_toc - profit_chaos

wip_chaos = df_chaos["Total WIP (ед.)"].iloc[-1]
wip_toc = df_toc["Total WIP (ед.)"].iloc[-1]

col1, col2, col3 = st.columns(3)
col1.metric("Прибыль БЕЗ Каната (Хаос)", f"{profit_chaos:,.0f} ₽".replace(",", " "))
col2.metric("Прибыль С Канатом (TOC)", f"{profit_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_profit:,.0f} ₽".replace(",", " "))
col3.metric("Незавершенка (Total WIP)", f"{wip_toc:.1f} ед.", delta=f"{wip_toc - wip_chaos:.1f} ед. (разгрузка)", delta_color="inverse")

# --- ГРАФИКИ ---
st.subheader("Динамика чистой прибыли (Net Profit)")
chart_profit = pd.DataFrame({
    "Без Каната (Традиционное управление)": df_chaos["Чистая прибыль (руб.)"].values,
    "С Канатом (Управление по TOC)": df_toc["Чистая прибыль (руб.)"].values
}, index=df_chaos["Час"])
st.line_chart(chart_profit)

col_g1, col_g2 = st.columns(2)
with col_g1:
    st.subheader("Накопление очереди в системе (Total WIP)")
    chart_wip = pd.DataFrame({
        "WIP без Каната": df_chaos["Total WIP (ед.)"].values,
        "WIP с Канатом TOC": df_toc["Total WIP (ед.)"].values
    }, index=df_chaos["Час"])
    st.line_chart(chart_wip)

with col_g2:
    st.subheader("Контрольная карта выхода узкого места (T3)")
    mean_t3 = df_toc["Выход узкого места T3"].mean()
    mr = df_toc["Выход узкого места T3"].diff().abs().mean()
    ucl = mean_t3 + 2.66 * mr
    lcl = max(0.0, mean_t3 - 2.66 * mr)
    
    chart_spc = pd.DataFrame({
        "Выход T3 (ед./час)": df_toc["Выход узкого места T3"].values,
        "Средняя (CL)": mean_t3,
        "Верхняя граница Уилера (UCL)": ucl,
        "Нижняя граница Уилера (LCL)": lcl
    }, index=df_toc["Час"])
    st.line_chart(chart_spc)

# --- УПРАВЛЕНЧЕСКИЙ ВЕРДИКТ (DMN) ---
st.subheader("Управленческий вердикт и правила DMN")
if diff_profit > 0:
    st.success(f"**Рекомендация:** Внедрение правила «Канат» (ограничение запуска по ритму 3-го этапа ~{a_toc} ед./час) сохранит компании **{diff_profit:,.0f} ₽** за {hours} часов за счет снижения замороженного капитала в очереди с {wip_chaos:.0f} до {wip_toc:.0f} единиц.".replace(",", " "))
else:
    st.warning("При текущих параметрах затраты на внедрение Каната превышают экономию от снижения запасов. Попробуйте увеличить горизонт анализа или стоимость удержания WIP.")
