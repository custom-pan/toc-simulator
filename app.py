import streamlit as st
import numpy as np
import pandas as pd

st.set_page_config(page_title="Стресс-тест бизнес-процесса (TOC + SPC)", layout="wide")

st.title("📊 Стресс-тест бизнес-процесса: TOC + SPC + Системная динамика")
st.markdown("Имитационная модель кросс-функционального процесса. Управление по методологии **Барабан — Буфер — Канат (DBR)**, контроль вариабельности по Уилеру (SPC) и степенные выбросы.")

# --- БОКОВАЯ ПАНЕЛЬ: ОБЩИЕ ПАРАМЕТРЫ ---
st.sidebar.header("1. Поток и Защитный Буфер TOC")
num_stages = st.sidebar.slider("Количество этапов в процессе", min_value=2, max_value=12, value=5, step=1)
demand = st.sidebar.number_input("Входящий спрос Demand (заказов/час)", min_value=1.0, value=10.0, step=1.0)
buffer_target = st.sidebar.number_input("Защитный буфер перед узким местом (ед.)", min_value=0.0, value=16.0, step=2.0)

st.sidebar.header("2. Деньги (Учет прохода по TOC)")
throughput_per_unit = st.sidebar.number_input("Проход (маржа) с 1 заказа (руб.)", min_value=10.0, value=1500.0, step=100.0)
fixed_opex = st.sidebar.number_input("Постоянные расходы OPEX (руб./час)", min_value=0.0, value=8000.0, step=500.0)
holding_cost_rate = st.sidebar.number_input("Стоимость заморозки 1 заказа в WIP (руб./час)", min_value=0.0, value=50.0, step=10.0)
rope_cost_per_hour = st.sidebar.number_input("Затраты на поддержание Каната TOC (руб./час)", min_value=0.0, value=200.0, step=50.0)

st.sidebar.header("3. Горизонт и доступ")
access_key = st.sidebar.text_input("Ключ доступа (для 1000 часов)", type="password")
if access_key == "START2026":
    st.sidebar.success("Полный доступ активен (1000 часов)")
    hours = st.sidebar.slider("Горизонт моделирования (часов)", min_value=40, max_value=1000, value=400, step=20)
else:
    st.sidebar.info("Демо-режим: 40 часов (1 рабочая неделя). Для 1000 часов введите ключ.")
    hours = 40
# --- ОСНОВНОЙ ЭКРАН: НАСТРОЙКА КАЖДОГО ЭТАПА ---
with st.expander("⚙️ Настройка мощностей и вариабельности для каждого этапа", expanded=True):
    st.markdown("Задайте параметры каждого этапа. **Алгоритм сам найдет этап с наименьшей мощностью и назначит его узким местом (Барабаном по TOC).**")
    stages_data = []
    cols_header = st.columns([3, 2, 3, 2])
    cols_header[0].markdown("**Название этапа**")
    cols_header[1].markdown("**Мощность (ед./час)**")
    cols_header[2].markdown("**Профиль вариабельности (SPC)**")
    cols_header[3].markdown("**Разброс (CV %)**")
    for i in range(num_stages):
        c1, c2, c3, c4 = st.columns([3, 2, 3, 2])
        default_cap = 8.0 if (i == 2 and num_stages >= 3) else 10.0
        default_name = f"Этап {i+1}" + (" (Ключевая операция)" if i == 2 else "")
        name = c1.text_input(f"Название {i+1}", value=default_name, key=f"name_{i}", label_visibility="collapsed")
        cap = c2.number_input(f"Мощность {i+1}", min_value=0.5, value=default_cap, step=0.5, key=f"cap_{i}", label_visibility="collapsed")
        dist_type = c3.selectbox(
            f"Тип {i+1}",
            ["Нормальный шум (SPC)", "Степенной закон (Черные лебеди)"],
            key=f"dist_{i}",
            label_visibility="collapsed"
        )
        cv_pct = c4.number_input(f"CV {i+1}", min_value=0, max_value=100, value=25, step=5, key=f"cv_{i}", label_visibility="collapsed")
        stages_data.append({
            "index": i,
            "name": name,
            "capacity": cap,
            "dist_type": dist_type,
            "cv": cv_pct / 100.0
        })

bottleneck = min(stages_data, key=lambda x: x["capacity"])
bn_idx = bottleneck["index"]
bn_name = bottleneck["name"]
bn_cap = bottleneck["capacity"]

st.info(f"🎯 **Автоматическая диагностика TOC:** Главным ограничением (Барабаном) определен **{bn_name}** (мощность **{bn_cap} ед./час**). Защитный буфер перед ним установлен на уровне **{buffer_target} ед.**")

# --- ФУНКЦИЯ СИМУЛЯЦИИ ДЛЯ N ЭТАПОВ ---
def run_simulation(use_dbr: bool, total_hours: int, dt: float = 1.0):
    steps = int(total_hours / dt)
    n = len(stages_data)
    rngs = [np.random.default_rng(111 * (i + 1)) for i in range(n)]
    wips = np.zeros(n - 1)
    fg = 0.0
    net_profit = 0.0
    starvation_hours = 0
    history = []
    prev_bn_flow = bn_cap
    for step in range(steps):
        t = (step + 1) * dt
        current_buffer = float(np.sum(wips[:bn_idx])) if bn_idx > 0 else 0.0
        if use_dbr:
            buffer_deficit = max(0.0, buffer_target - current_buffer)
            rope_limit = (prev_bn_flow + buffer_deficit) / dt
        else:
            rope_limit = float('inf')
        flows = np.zeros(n)
        for i in range(n):
            cap = stages_data[i]["capacity"]
            cv = stages_data[i]["cv"]
            dist_type = stages_data[i]["dist_type"]
            rng = rngs[i]
            if dist_type == "Нормальный шум (SPC)":
                raw_cap = max(0.0, rng.normal(cap, cap * cv))
            else:
                if rng.random() < (cv * 0.25):
                    shock = rng.pareto(1.5) + 2.0
                    raw_cap = cap / shock
                else:
                    raw_cap = max(0.0, rng.normal(cap, cap * (cv * 0.5)))
            if i == 0:
                flows[i] = min(raw_cap, rope_limit) if use_dbr else raw_cap
            else:
                flows[i] = min(raw_cap, wips[i - 1] / dt)
        if bn_idx > 0 and (wips[bn_idx - 1] / dt) < bn_cap * 0.9:
            starvation_hours += 1
        shipments = min(demand, fg / dt)
        for i in range(n - 1):
            wips[i] = max(0.0, wips[i] + (flows[i] - flows[i + 1]) * dt)
        fg = max(0.0, fg + (flows[-1] - shipments) * dt)
        total_wip = float(np.sum(wips))
        wip_before_bn = float(wips[bn_idx - 1]) if bn_idx > 0 else 0.0
        hourly_throughput = shipments * throughput_per_unit
        hourly_holding = total_wip * holding_cost_rate
        hourly_rope_cost = rope_cost_per_hour if use_dbr else 0.0
        net_profit += (hourly_throughput - fixed_opex - hourly_holding - hourly_rope_cost) * dt
        prev_bn_flow = flows[bn_idx]
        history.append({
            "Час": t,
            "Total WIP (ед.)": total_wip,
            "Буфер перед Барабаном": wip_before_bn,
            "Выход Барабана": flows[bn_idx],
            "Чистая прибыль (руб.)": net_profit
        })
    return pd.DataFrame(history), starvation_hours
# --- ЗАПУСК ДВУХ СЦЕНАРИЕВ ---
df_chaos, starv_chaos = run_simulation(use_dbr=False, total_hours=hours)
df_toc, starv_toc = run_simulation(use_dbr=True, total_hours=hours)

profit_chaos = df_chaos["Чистая прибыль (руб.)"].iloc[-1]
profit_toc = df_toc["Чистая прибыль (руб.)"].iloc[-1]
diff_profit = profit_toc - profit_chaos
wip_chaos = df_chaos["Total WIP (ед.)"].iloc[-1]
wip_toc = df_toc["Total WIP (ед.)"].iloc[-1]

col1, col2, col3 = st.columns(3)
col1.metric("Прибыль БЕЗ Каната (Хаос)", f"{profit_chaos:,.0f} ₽".replace(",", " "))
col2.metric("Прибыль С Канатом и Буфером (TOC)", f"{profit_toc:,.0f} ₽".replace(",", " "), delta=f"{diff_profit:,.0f} ₽".replace(",", " "))
col3.metric("Незавершенка (Total WIP)", f"{wip_toc:.1f} ед.", delta=f"{wip_toc - wip_chaos:.1f} ед. (разгрузка)", delta_color="inverse")

# --- ГРАФИКИ ---
st.subheader("Динамика чистой прибыли (Net Profit)")
chart_profit = pd.DataFrame({
    "Без Каната (Традиционное управление)": df_chaos["Чистая прибыль (руб.)"].values,
    "С Канатом и Буфером (Управление по TOC)": df_toc["Чистая прибыль (руб.)"].values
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
    st.subheader(f"Контрольная карта Уилера: {bn_name}")
    mean_bn = df_toc["Выход Барабана"].mean()
    mr = df_toc["Выход Барабана"].diff().abs().mean()
    ucl = mean_bn + 2.66 * mr
    lcl = max(0.0, mean_bn - 2.66 * mr)
    chart_spc = pd.DataFrame({
        "Выход Барабана (ед./час)": df_toc["Выход Барабана"].values,
        "Средняя (CL)": mean_bn,
        "Верхняя граница Уилера (UCL)": ucl,
        "Нижняя граница Уилера (LCL)": lcl
    }, index=df_toc["Час"])
    st.line_chart(chart_spc)

# --- ТАБЛИЦА БИЗНЕС-ПРАВИЛ DMN ---
st.subheader("🧠 Управленческий вердикт и бизнес-правила DMN")

breakeven_units = (fixed_opex + rope_cost_per_hour) / throughput_per_unit
real_avg_output = df_toc["Выход Барабана"].mean()

if profit_toc < 0:
    rec_cap = breakeven_units * 1.15
    rec_opex = real_avg_output * throughput_per_unit * 0.85
    rec_margin = (fixed_opex / max(0.1, real_avg_output)) * 1.15
    t1 = f"🚨 КРИТИЧЕСКИЙ СИГНАЛ (DMN-Правило №1 — Операционный убыток): Бизнес работает в минус! Итоговый убыток за {hours} ч. составил {profit_toc:,.0f} ₽. "
    t2 = f"Реальный средний выход узкого места составляет {real_avg_output:.1f} ед./час, а для покрытия OPEX ({fixed_opex:,.0f} ₽/час) нужно минимум {breakeven_units:.1f} ед./час. "
    t3 = f"Решение: увеличьте мощность «{bn_name}» до {rec_cap:.1f} ед./час, либо снизьте OPEX до {rec_opex:,.0f} ₽/час, либо поднимите маржу заказа до {rec_margin:,.0f} ₽."
    st.error((t1 + t2 + t3).replace(",", " "))
else:
    t_win = f"✅ Финансовая устойчивость (DMN-Правило №1): Бизнес генерирует чистую прибыль {profit_toc:,.0f} ₽ за {hours} ч. (точка безубыточности {breakeven_units:.1f} ед./час пройдена)."
    st.success(t_win.replace(",", " "))

if bn_idx > 0 and starv_toc > (hours * 0.15):
    t_st = f"⚠️ Голодание узкого места (DMN-Правило №2): «{bn_name}» простаивало без задач {starv_toc} ч. из {hours} ч. Увеличьте «Защитный буфер» слева (сейчас {buffer_target:.0f} ед.) до {bn_cap * 3:.0f} ед."
    st.warning(t_st)

if diff_profit > 0:
    t_dbr = f"💡 Эффект внедрения DBR (DMN-Правило №3): Связка «Канат + Буфер» сэкономила {diff_profit:,.0f} ₽ по сравнению с хаотичным запуском за счет разгрузки WIP с {wip_chaos:.0f} до {wip_toc:.0f} ед."
    st.info(t_dbr.replace(",", " "))
else:
    t_neu = f"ℹ️ Сравнение режимов (DMN-Правило №3): На горизонте {hours} ч. при текущей стоимости хранения ({holding_cost_rate} ₽/час) затраты на Канат ({rope_cost_per_hour} ₽/час) еще не окупились. Попробуйте увеличить горизонт анализа."
    st.info(t_neu)
