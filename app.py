import json
from datetime import datetime, date
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(page_title="TOC & SPC Stress-Test", page_icon="📈", layout="wide")

# --- ЕДИНЫЙ РЕЕСТР PRO-КЛЮЧЕЙ С АВТОМАТИЧЕСКИМ ОТКЛЮЧЕНИЕМ ПО ДАТЕ ---
KEYS_EXPIRY = {
    "TOC#DBR_947xK!26": "2030-12-31",  # Ваш личный мастер-ключ для демонстраций
    "GENIRI2026": "2026-12-30",        # Временный ключ для Geniri (на 30 дней)
    "ITEAM2026": "2026-12-30",         # Временный ключ для iTeam (на 30 дней)
}

def check_pro_key(raw_key: str) -> bool:
    clean_k = raw_key.strip()
    if clean_k not in KEYS_EXPIRY:
        return False
    return date.today().isoformat() <= KEYS_EXPIRY[clean_k]

st.sidebar.markdown("### 🌐 Language / Язык / 语言")
lang = st.sidebar.radio("lang_select", ["РУС", "EN", "中文"], horizontal=True, label_visibility="collapsed")


T = {}
T["РУС"] = {
    "title": "📈 Операционный стресс-тест бизнес-процесса",
    "subtitle": "Теория ограничений (DBR) • Учет прохода (Throughput Accounting) • Карты Шухарта-Уилера (SPC)",
    "panel": "🎛️ Панель управления",
    "preset_lbl": "🏢 Отраслевой шаблон бизнеса",
    "sec1": "1. Поток, Партии и Буфер TOC",
    "mode_lbl": "Режим передачи между этапами:",
    "mode_batch": "Часовыми партиями (DT = 1 ч.)",
    "mode_op": "Поштучный поток (Динамический DT)",
    "num_st": "Количество этапов",
    "demand": "Входящий спрос (заказов/час)",
    "buffer": "Защитный буфер перед Барабаном (ед.)",
    "sec2": "2. Экономика (Throughput Accounting)",
    "margin": "Проход / маржа с 1 заказа (₽)",
    "opex": "Постоянные расходы OPEX (₽/час)",
    "hold": "Стоимость заморозки 1 ед. в WIP (₽/час)",
    "rope": "Затраты на Канат TOC (₽/час)",
    "sec3": "3. Горизонт и PRO-доступ",
    "key_lbl": "Ключ доступа (PRO-режим)",
    "key_ok": "PRO-режим активен (до 1000 ч.)",
    "key_demo": "Демо-версия: 40 ч. (1 неделя). Для 1000 ч. введите ключ.",
    "horizon": "Горизонт прогноза (часов)",
    "sec4": "💾 Сохранение и загрузка модели",
    "btn_save_cfg": "📥 Скачать настройки (.json)",
    "lbl_load_cfg": "📤 Загрузить ранее сохраненный .json",
    "msg_loaded": "✅ Настройки клиента загружены из файла!",
    "arch": "⚙️ Архитектура процесса: мощности, вариабельность и начальное НЗП (WIP)",
    "col_name": "Название этапа", "col_cap": "Мощность (ед./ч)", "col_dist": "Модель вариабельности",
    "col_cv": "Разброс (CV %)", "col_wip": "Нач. НЗП (ед.)",
    "dist_norm": "Нормальный шум (SPC)", "dist_pow": "Степенной закон (Черные лебеди)",
    "stage_def": "Этап", "h_unit": "ч", "m_unit": "мин", "cur": "₽", "u_hr": "ед./ч", "u": "ед.",
    "bn_banner": "🎯 **Барабан TOC:** **{bn}** ({cap} ед./ч) • **Режим:** **{mode}** • **Начальное НЗП:** **{wip} ед.** • **Чистый Cycle Time:** **{ct}**",
    "m_batch_lbl": "Часовые партии (DT = 1 ч.)",
    "m_op_lbl": "Поштучный поток (DT = {dt} мин, {steps} шаг./ч)",
    "k1": "Прибыль С Канатом (TOC)", "k1_d": "{val} к хаосу",
    "k2": "Потери на заморозке WIP", "k2_d": "{val} экономии",
    "k3": "Чистый Cycle Time", "k4": "Lead Time С Канатом (TOC)", "k4_d": "{val} быстрее",
    "tab1": "💰 Финансовый результат (Net Profit)", "tab2": "⏱️ Cycle Time vs Lead Time и Буфер",
    "tab3": "📉 Карта Уилера (SPC)", "tab4": "ℹ️ О модели и границы применимости",
    "g1_title": "Накопленная чистая прибыль (Net Profit)", "g1_toc": "С Канатом и Буфером (TOC)", "g1_ch": "Без Каната (Хаос)",
    "g2_title": "Сравнение Lead Time и Cycle Time (часы)", "g2_ch": "Lead Time БЕЗ Каната", "g2_toc": "Lead Time С Канатом (TOC)", "g2_ct": "Чистый Cycle Time ({ct})",
    "g3_title": "Очереди WIP и Защитный буфер (ед.)", "g3_wch": "Общая очередь WIP (Без Каната)", "g3_wtoc": "Общая очередь WIP (С Канатом)", "g3_buf": "Буфер перед Барабаном (TOC)", "g3_tgt": "Цель буфера ({buf} ед.)",
    "g4_title": "Контрольная карта Шухарта-Уилера: {bn}", "g4_out": "Выход Барабана",
    "dmn_hdr": "🧠 Управленческий вердикт (DMN-матрица)",
    "btn_rep": "📄 Скачать управленческий отчет (HTML / Печать в PDF)",
    "dmn_loss": "🚨 **Убыточная экономика потока (DMN-Правило №1):** Убыток за {h} ч. составил **{p}**. Для покрытия расходов ({burn}/ч) нужен Проход не ниже **{be} ед./ч** (факт: **{act} ед./ч**). Расширьте «{bn}» до **{rcap} ед./ч** или снизьте OPEX до **{ropex}/ч**.",
    "dmn_win": "✅ **Прибыльная модель (DMN-Правило №1):** Чистая прибыль за {h} ч. составила **{p}** (на **{diff}** выше, чем без Каната TOC за счет экономии на заморозке НЗП **{hsav}**).",
    "dmn_buf": "💰 **Точка роста Прохода (DMN-Правило №2):** Из-за нехватки буфера перед «{bn}» потеряно **{lu} ед.** Прохода (**{lrub}**). Увеличение буфера до **{nbuf} ед.** обойдется в **{bcost}** на хранение, но принесет до **{bnet}** чистой прибыли.",
    "dmn_wip": "🧹 **Разморозка капитала (DMN-Правило №3):** Избыточное начальное НЗП (**{iwip} ед.** при буфере **{buf} ед.**) съело **{hloss}** на хранении. Канат TOC расчистил завал и сократил Lead Time с **{ltc}** до **{ltt}**.",
    "ab_h1": "### ✅ Где модель дает максимальный эффект",
    "ab_t1": "- **Потоковые производства:** поиск заторов, расчет буферов, снижение заморозки капитала.\n- **B2B-продажи и услуги:** почему ускорение продаж без расширения исполнения не растит прибыль.\n- **Автосервисы (СТО):** баланс загрузки постов и ожидания запчастей.\n- **Маркетплейсы:** защита от срывов отгрузок и затоваривания.\n- **ИТ и ИИ-агенты:** обоснование WIP-лимитов (DBR) для сокращения Lead Time.",
    "ab_h2": "### ⚠️ Объективные ограничения модели",
    "ab_t2": "1. **Линейный поток:** прямой конвейер без параллельных сборок и петель возврата.\n2. **Одно главное ограничение:** фиксируется один Барабан с минимальной мощностью.\n3. **Повторяющиеся потоки:** не для разовых мегапроектов (где нужен CCPM).\n4. **Однородность заказов:** усредненный проход; разные линейки тестируются отдельно.\n5. **Стационарность спроса:** средний спрос постоянен внутри прогона."
}
T["EN"] = {
    "title": "📈 Business Process Operational Stress-Test",
    "subtitle": "Theory of Constraints (DBR) • Throughput Accounting • Wheeler Control Charts (SPC)",
    "panel": "🎛️ Control Panel",
    "preset_lbl": "🏢 Industry Business Template",
    "sec1": "1. Flow, Batches & TOC Buffer",
    "mode_lbl": "Transfer mode between stages:",
    "mode_batch": "Hourly batches (DT = 1 h)",
    "mode_op": "One-Piece Flow (Dynamic DT)",
    "num_st": "Number of stages",
    "demand": "Incoming demand (orders/hr)",
    "buffer": "Protective buffer before Drum (units)",
    "sec2": "2. Economics (Throughput Accounting)",
    "margin": "Throughput / margin per order ($)",
    "opex": "Fixed Operating Expenses OPEX ($/hr)",
    "hold": "WIP holding cost per unit ($/hr)",
    "rope": "TOC Rope management cost ($/hr)",
    "sec3": "3. Horizon & PRO Access",
    "key_lbl": "Access Key (PRO mode)",
    "key_ok": "PRO mode active (up to 1000 hrs)",
    "key_demo": "Demo mode: 40 hrs (1 week). Enter key for 1000 hrs.",
    "horizon": "Simulation horizon (hours)",
    "sec4": "💾 Save & Load Model",
    "btn_save_cfg": "📥 Download Settings (.json)",
    "lbl_load_cfg": "📤 Load saved .json file",
    "msg_loaded": "✅ Client settings loaded from file!",
    "arch": "⚙️ Process Architecture: Capacities, Variability & Initial WIP",
    "col_name": "Stage Name", "col_cap": "Capacity (u/hr)", "col_dist": "Variability Model",
    "col_cv": "Spread (CV %)", "col_wip": "Init. WIP (units)",
    "dist_norm": "Normal Noise (SPC)", "dist_pow": "Power Law (Black Swans)",
    "stage_def": "Stage", "h_unit": "h", "m_unit": "min", "cur": "$", "u_hr": "u/hr", "u": "units",
    "bn_banner": "🎯 **TOC Drum:** **{bn}** ({cap} u/hr) • **Mode:** **{mode}** • **Initial WIP:** **{wip} units** • **Pure Cycle Time:** **{ct}**",
    "m_batch_lbl": "Hourly batches (DT = 1 h)",
    "m_op_lbl": "One-Piece Flow (DT = {dt} min, {steps} steps/hr)",
    "k1": "Net Profit WITH Rope (TOC)", "k1_d": "{val} vs chaos",
    "k2": "WIP Holding Losses", "k2_d": "{val} saved",
    "k3": "Pure Cycle Time", "k4": "Lead Time WITH Rope (TOC)", "k4_d": "{val} faster",
    "tab1": "💰 Financial Result (Net Profit)", "tab2": "⏱️ Cycle Time vs Lead Time & Buffer",
    "tab3": "📉 Wheeler Chart (SPC)", "tab4": "ℹ️ About Model & Limitations",
    "g1_title": "Cumulative Net Profit", "g1_toc": "With Rope & Buffer (TOC)", "g1_ch": "Without Rope (Chaos)",
    "g2_title": "Lead Time vs Cycle Time Comparison (hours)", "g2_ch": "Lead Time WITHOUT Rope", "g2_toc": "Lead Time WITH Rope (TOC)", "g2_ct": "Pure Cycle Time ({ct})",
    "g3_title": "WIP Queues & Protective Buffer (units)", "g3_wch": "Total WIP (Without Rope)", "g3_wtoc": "Total WIP (With Rope)", "g3_buf": "Buffer before Drum (TOC)", "g3_tgt": "Buffer Target ({buf} units)",
    "g4_title": "Shewhart-Wheeler Control Chart: {bn}", "g4_out": "Drum Output",
    "dmn_hdr": "🧠 Management Verdict (DMN Matrix)",
    "btn_rep": "📄 Download Management Report (HTML / Print to PDF)",
    "dmn_loss": "🚨 **Unprofitable Flow (DMN Rule #1):** Net loss over {h} hrs is **{p}**. To cover total costs ({burn}/hr), Throughput must be at least **{be} u/hr** (actual: **{act} u/hr**). Expand «{bn}» to **{rcap} u/hr** or cut OPEX to **{ropex}/hr**.",
    "dmn_win": "✅ **Profitable Model (DMN Rule #1):** Net profit over {h} hrs is **{p}** (**{diff}** higher than without TOC Rope, saving **{hsav}** in WIP holding costs).",
    "dmn_buf": "💰 **Throughput Growth Point (DMN Rule #2):** Buffer starvation before «{bn}» lost **{lu} units** of Throughput (**{lrub}**). Increasing buffer to **{nbuf} units** costs **{bcost}** in holding, yielding up to **{bnet}** net gain.",
    "dmn_wip": "🧹 **Working Capital Release (DMN Rule #3):** Excess initial WIP (**{iwip} units** vs **{buf} units** buffer) cost **{hloss}** in holding. TOC Rope cleared the backlog and cut Lead Time from **{ltc}** to **{ltt}**.",
    "ab_h1": "### ✅ Best-Fit Business Scenarios",
    "ab_t1": "- **Job-shop Manufacturing:** bottleneck detection, buffer sizing, reducing frozen capital.\n- **B2B Sales & Services:** why accelerating lead-gen without expanding delivery fails to grow profit.\n- **Auto Repair Shops:** balancing bay utilization against spare-part delays.\n- **E-commerce & Fulfillment:** preventing shipping bottlenecks and overstocking.\n- **IT & AI Agents:** justifying WIP limits (DBR) to slash Lead Time.",
    "ab_h2": "### ⚠️ Objective Model Limitations",
    "ab_t2": "1. **Linear Sequence:** sequential flow without parallel branches or rework loops.\n2. **Single Primary Constraint:** locks onto one minimum-capacity Drum.\n3. **Repetitive Flows Only:** not intended for one-off mega-projects (CCPM).\n4. **Order Homogeneity:** uses average throughput; distinct lines run separately.\n5. **Stationary Demand:** average demand stays constant per run."
}

T["中文"] = {
    "title": "📈 业务流程运营压力测试系统",
    "subtitle": "约束理论 (DBR) • 有效产出会计 (Throughput Accounting) • 休哈特-惠勒控制图 (SPC)",
    "panel": "🎛️ 控制面板",
    "preset_lbl": "🏢 行业业务模板",
    "sec1": "1. 流量、批量与 TOC 缓冲",
    "mode_lbl": "工序间传递模式：",
    "mode_batch": "按小时批量传递 (DT = 1 小时)",
    "mode_op": "单件流模式 (动态 DT)",
    "num_st": "流程阶段数量",
    "demand": "外部需求速率 (单/小时)",
    "buffer": "瓶颈前保护缓冲 (件)",
    "sec2": "2. 财务参数 (有效产出会计)",
    "margin": "单笔订单有效产出/毛利 (¥)",
    "opex": "固定运营费用 OPEX (¥/小时)",
    "hold": "在制品 WIP 积压成本 (¥/件·小时)",
    "rope": "TOC 绳子机制管理成本 (¥/小时)",
    "sec3": "3. 仿真周期与专业版权限",
    "key_lbl": "访问密钥 (PRO 专业版)",
    "key_ok": "专业版已激活 (最长 1000 小时)",
    "key_demo": "演示版：40 小时 (1周)。输入密钥解锁 1000 小时。",
    "horizon": "仿真预测周期 (小时)",
    "sec4": "💾 保存与加载模型参数",
    "btn_save_cfg": "📥 导出配置文件 (.json)",
    "lbl_load_cfg": "📤 导入已保存的 .json 文件",
    "msg_loaded": "✅ 已成功加载客户配置文件！",
    "arch": "⚙️ 流程架构：产能、波动率与期初在制品 (WIP)",
    "col_name": "阶段名称", "col_cap": "产能 (件/小时)", "col_dist": "波动分布模型",
    "col_cv": "波动率 (CV %)", "col_wip": "期初 WIP (件)",
    "dist_norm": "正态噪声 (SPC)", "dist_pow": "幂律分布 (黑天鹅事件)",
    "stage_def": "阶段", "h_unit": "小时", "m_unit": "分钟", "cur": "¥", "u_hr": "件/小时", "u": "件",
    "bn_banner": "🎯 **TOC 鼓点 (瓶颈)：** **{bn}** ({cap} 件/小时) • **模式：** **{mode}** • **期初 WIP：** **{wip} 件** • **纯加工周期 (Cycle Time)：** **{ct}**",
    "m_batch_lbl": "按小时批量传递 (DT = 1 小时)",
    "m_op_lbl": "单件流模式 (DT = {dt} 分钟, {steps} 步/小时)",
    "k1": "采用绳子机制净利润 (TOC)", "k1_d": "较无序状态 {val}",
    "k2": "在制品 WIP 积压损失", "k2_d": "节省 {val}",
    "k3": "纯加工时间 (Cycle Time)", "k4": "采用绳子机制交付周期 (Lead Time)", "k4_d": "提速 {val}",
    "tab1": "💰 财务绩效 (净利润)", "tab2": "⏱️ 加工时间 vs 交付周期与缓冲",
    "tab3": "📉 惠勒控制图 (SPC)", "tab4": "ℹ️ 模型说明与适用边界",
    "g1_title": "累计净利润趋势 (Net Profit)", "g1_toc": "采用鼓-缓冲-绳 (TOC)", "g1_ch": "无绳子控制 (无序状态)",
    "g2_title": "交付周期 (Lead Time) 与纯加工时间对比 (小时)", "g2_ch": "无绳子控制 Lead Time", "g2_toc": "采用绳子控制 Lead Time (TOC)", "g2_ct": "纯加工时间 ({ct})",
    "g3_title": "在制品队列 (WIP) 与保护缓冲 (件)", "g3_wch": "总在制品 WIP (无绳子)", "g3_wtoc": "总在制品 WIP (有绳子)", "g3_buf": "瓶颈前保护缓冲 (TOC)", "g3_tgt": "目标缓冲 ({buf} 件)",
    "g4_title": "休哈特-惠勒控制图：{bn}", "g4_out": "瓶颈实际产出",
    "dmn_hdr": "🧠 管理决策建议 (DMN 规则矩阵)",
    "btn_rep": "📄 下载管理分析报告 (HTML / 打印为 PDF)",
    "dmn_loss": "🚨 **流程亏损预警 (DMN 规则 #1)：** {h} 小时内净亏损 **{p}**。为覆盖总成本 ({burn}/小时)，有效产出需达到 **{be} 件/小时** (实际：**{act} 件/小时**)。建议将「{bn}」扩产至 **{rcap} 件/小时**，或将 OPEX 降至 **{ropex}/小时**。",
    "dmn_win": "✅ **盈利模型 (DMN 规则 #1)：** {h} 小时内净利润为 **{p}** (较无 TOC 绳子控制高出 **{diff}**，其中减少在制品积压损失 **{hsav}**)。",
    "dmn_buf": "💰 **有效产出增长点 (DMN 规则 #2)：** 因「{bn}」前缓冲不足导致停工损失 **{lu} 件**有效产出 (**{lrub}**)。将缓冲增至 **{nbuf} 件**仅增加 **{bcost}** 持有成本，却可带来高达 **{bnet}** 的净收益。",
    "dmn_wip": "🧹 **营运资金释放 (DMN 规则 #3)：** 期初过高的在制品 (**{iwip} 件** vs 目标缓冲 **{buf} 件**) 造成了 **{hloss}** 积压损失。TOC 绳子机制暂停了过量投料并清理积压，将交付周期从 **{ltc}** 缩短至 **{ltt}**。",
    "ab_h1": "### ✅ 最适用的业务场景",
    "ab_t1": "- **离散制造与加工车间：** 识别瓶颈、测算保护缓冲、减少营运资金积压。\n- **B2B 销售与复杂服务：** 证明在交付瓶颈未扩大前盲目增加前端获客无法提升净利润。\n- **汽车维修服务中心：** 平衡工位利用率与零配件延迟（黑天鹅事件）。\n- **跨境电商与履约中心：** 防止发货拥堵与库存积压。\n- **IT 研发与 AI 智能体部署：** 论证在制品限制 (WIP Limit / DBR) 对缩短交付周期的价值。",
    "ab_h2": "### ⚠️ 模型的客观局限性",
    "ab_t2": "1. **线性串联流程：** 模拟顺序流程，暂不包含复杂并行装配与返工闭环。\n2. **单一核心瓶颈：** 算法锁定产能最低的单一鼓点资源。\n3. **仅限重复性流式业务：** 不适用于一次性大型工程项目 (CCPM)。\n4. **订单同质化假设：** 采用平均单件有效产出与节拍。\n5. **需求平稳假设：** 单次仿真内平均需求保持恒定。"
}
tx = T[lang]

def fmt_hm(hours_val: float) -> str:
    sign = "-" if hours_val < 0 else ""
    total_mins = int(round(abs(hours_val) * 60))
    h, m = total_mins // 60, total_mins % 60
    if h == 0:
        return f"{sign}{m} {tx['m_unit']}"
    return f"{sign}{h} {tx['h_unit']} {m:02d} {tx['m_unit']}"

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
    header[data-testid="stHeader"] { display: none; }

</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div class="hero-banner">
    <h1>{tx['title']}</h1>
    <p>{tx['subtitle']}</p>
</div>
""", unsafe_allow_html=True)
with st.expander("Как положение узкого места («Барабана») влияет на длину «Каната» и буфер?"):
    st.markdown("""
    В симуляторе «Барабаном» автоматически становится этап с **наименьшей мощностью**. В зависимости от его места в цепочке меняется физика управления потоком:
    * **В начале цепочки (Этап 1):** «Барабан» сам регулирует вход из внешнего спроса — защитный буфер и «Канат» перед ним не нужны, а остальные этапы работают как свободный отвод.
    * **В середине цепочки (классический DBR):** «Канат» связывает первый этап с буфером перед «Барабаном». Чем дальше узкое место от старта, тем длиннее участок накопления вариабельности и тем важнее точный размер защитного буфера.
    * **В конце цепочки (финальный этап):** «Канат» охватывает весь процесс целиком (от входа в Этап 1 до предфинишного буфера), защищая всю цепочку от раздувания незавершенного производства (НЗП).
    """)


PRESETS = {
    "1. Производство / Job-Shop / 离散制造": {
        "demand": 9.0, "buffer": 20.0, "margin": 3500.0, "opex": 15000.0, "hold": 80.0, "rope": 300.0,
        "stages": [
            ({"РУС": "Замеры и раскрой", "EN": "Cutting & Prep", "中文": "测量与下料"}, 10.0, "norm", 20, 6.0),
            ({"РУС": "Подготовка деталей", "EN": "Machining", "中文": "零件加工"}, 10.0, "norm", 25, 6.0),
            ({"РУС": "Сборка и покраска", "EN": "Assembly & Paint", "中文": "组装与喷涂"}, 7.0, "norm", 25, 18.0),
            ({"РУС": "Контроль ОТК", "EN": "Quality Control", "中文": "质量检验"}, 10.0, "norm", 15, 4.0),
            ({"РУС": "Доставка и монтаж", "EN": "Delivery & Install", "中文": "交付与安装"}, 9.0, "norm", 25, 4.0),
        ]
    },
    "2. B2B-продажи / B2B Sales / B2B销售": {
        "demand": 10.0, "buffer": 22.0, "margin": 5000.0, "opex": 20000.0, "hold": 100.0, "rope": 400.0,
        "stages": [
            ({"РУС": "Квалификация лида", "EN": "Lead Qualification", "中文": "线索筛选"}, 12.0, "norm", 25, 8.0),
            ({"РУС": "Подготовка КП", "EN": "Proposal Prep", "中文": "方案报价"}, 10.0, "norm", 30, 8.0),
            ({"РУС": "Согласование договора", "EN": "Contract Approval", "中文": "合同审批"}, 7.0, "norm", 35, 16.0),
            ({"РУС": "Выставление счета", "EN": "Invoicing", "中文": "开具发票"}, 12.0, "norm", 15, 4.0),
            ({"РУС": "Закрытие акта", "EN": "Closing & Sign-off", "中文": "验收结算"}, 12.0, "norm", 15, 4.0),
        ]
    },
    "3. Автосервис / Auto Repair / 汽车维修": {
        "demand": 5.0, "buffer": 12.0, "margin": 4000.0, "opex": 10000.0, "hold": 90.0, "rope": 250.0,
        "stages": [
            ({"РУС": "Приемка и диагностика", "EN": "Intake & Diagnostics", "中文": "接车与诊断"}, 6.0, "norm", 20, 4.0),
            ({"РУС": "Подбор запчастей", "EN": "Parts Sourcing", "中文": "配件采购"}, 6.0, "pow", 35, 5.0),
            ({"РУС": "Пост моториста", "EN": "Main Repair Bay", "中文": "核心维修工位"}, 4.0, "norm", 25, 12.0),
            ({"РУС": "Тест-драйв", "EN": "Road Test", "中文": "路试检验"}, 6.0, "norm", 15, 3.0),
            ({"РУС": "Выдача авто", "EN": "Handover & Billing", "中文": "交车结算"}, 7.0, "norm", 15, 3.0),
        ]
    },
    "4. Маркетплейсы / E-Commerce / 跨境电商": {
        "demand": 12.0, "buffer": 28.0, "margin": 800.0, "opex": 5000.0, "hold": 25.0, "rope": 150.0,
        "stages": [
            ({"РУС": "Приемка товара", "EN": "Goods Receiving", "中文": "入库清点"}, 15.0, "norm", 15, 10.0),
            ({"РУС": "Упаковка и стикеровка", "EN": "Packing & Labeling", "中文": "打包贴标"}, 14.0, "norm", 20, 10.0),
            ({"РУС": "Отгрузка на склад МП", "EN": "Hub Dispatch", "中文": "干线发运"}, 9.0, "pow", 30, 22.0),
            ({"РУС": "Доставка до ПВЗ", "EN": "Last-Mile Delivery", "中文": "末端配送"}, 12.0, "norm", 20, 8.0),
            ({"РУС": "Выкуп и выплата", "EN": "Payout Settlement", "中文": "签收结算"}, 12.0, "norm", 20, 8.0),
        ]
    },
    "5. ИТ и ИИ-агенты / IT & AI / 研发与AI": {
        "demand": 6.0, "buffer": 12.0, "margin": 6000.0, "opex": 14000.0, "hold": 120.0, "rope": 350.0,
        "stages": [
            ({"РУС": "Сбор требований", "EN": "Requirements", "中文": "需求分析"}, 8.0, "norm", 20, 6.0),
            ({"РУС": "Разработка и код", "EN": "Development", "中文": "代码开发"}, 7.0, "norm", 30, 6.0),
            ({"РУС": "Ревью и QA-тест", "EN": "Code Review & QA", "中文": "代码审查与测试"}, 4.0, "pow", 30, 14.0),
            ({"РУС": "Выкатка в прод", "EN": "Production Deploy", "中文": "生产环境部署"}, 8.0, "norm", 15, 3.0),
            ({"РУС": "Мониторинг SLA", "EN": "SLA Monitoring", "中文": "SLA 运维监控"}, 9.0, "norm", 15, 3.0),
        ]
    }
}

st.sidebar.markdown(f"### {tx['panel']}")
selected_preset = st.sidebar.selectbox(tx["preset_lbl"], list(PRESETS.keys()))
p_data = PRESETS[selected_preset]

loaded_cfg = None
with st.sidebar.expander(tx["sec4"], expanded=False):
    uploaded_file = st.file_uploader(tx["lbl_load_cfg"], type=["json"], key="cfg_uploader")
    if uploaded_file is not None:
        try:
            loaded_cfg = json.load(uploaded_file)
            st.success(tx["msg_loaded"])
        except Exception:
            st.error("Invalid JSON file")
    save_slot = st.empty()

cfg_src = loaded_cfg if loaded_cfg else p_data
cfg_tag = f"custom_{uploaded_file.name}" if uploaded_file else selected_preset

with st.sidebar.expander(tx["sec1"], expanded=True):
    def_mode_idx = 1 if (loaded_cfg and loaded_cfg.get("one_piece")) else 0
    transfer_mode = st.radio(tx["mode_lbl"], [tx["mode_batch"], tx["mode_op"]], index=def_mode_idx, key=f"tm_{cfg_tag}")
    is_one_piece = (transfer_mode == tx["mode_op"])
    num_stages = st.slider(tx["num_st"], 2, 12, len(cfg_src["stages"]), key=f"ns_{cfg_tag}")
    demand = st.number_input(tx["demand"], 1.0, 1000.0, float(cfg_src["demand"]), 1.0, key=f"dem_{cfg_tag}")
    buffer_target = st.number_input(tx["buffer"], 0.0, 500.0, float(cfg_src["buffer"]), 2.0, key=f"buf_{cfg_tag}")

with st.sidebar.expander(tx["sec2"], expanded=True):
    throughput_per_unit = st.number_input(tx["margin"], 10.0, 1000000.0, float(cfg_src["margin"]), 100.0, key=f"mar_{cfg_tag}")
    fixed_opex = st.number_input(tx["opex"], 0.0, 1000000.0, float(cfg_src["opex"]), 500.0, key=f"opx_{cfg_tag}")
    holding_cost_rate = st.number_input(tx["hold"], 0.0, 50000.0, float(cfg_src["hold"]), 10.0, key=f"hld_{cfg_tag}")
    rope_cost_per_hour = st.number_input(tx["rope"], 0.0, 50000.0, float(cfg_src["rope"]), 50.0, key=f"rop_{cfg_tag}")

with st.sidebar.expander(tx["sec3"], expanded=True):
    access_key = st.text_input(tx["key_lbl"], type="password")
    is_pro = check_pro_key(access_key)
    if is_pro:
        exp_date = KEYS_EXPIRY[access_key.strip()]
        st.success(f"{tx['key_ok']} (до {exp_date})")
        hours = st.slider(tx["horizon"], 40, 1000, 400, 20)
    else:
        if access_key.strip():
            st.error("❌ Ключ недействителен или срок его действия истек.")
        st.caption(tx["key_demo"])
        hours = 40

with st.expander(tx["arch"], expanded=True):
    stages_data = []
    h1, h2, h3, h4, h5 = st.columns([2.2, 1.2, 2.0, 1.0, 1.3])
    h1.markdown(f"**{tx['col_name']}**")
    h2.markdown(f"**{tx['col_cap']}**")
    h3.markdown(f"**{tx['col_dist']}**")
    h4.markdown(f"**{tx['col_cv']}**")
    h5.markdown(f"**{tx['col_wip']}**")
    dist_opts = [tx["dist_norm"], tx["dist_pow"]]
    for i in range(num_stages):
        c1, c2, c3, c4, c5 = st.columns([2.2, 1.2, 2.0, 1.0, 1.3])
        if i < len(cfg_src["stages"]):
            st_item = cfg_src["stages"][i]
            raw_name, def_cap, d_code, def_cv, def_wip = st_item[0], float(st_item[1]), st_item[2], int(st_item[3]), float(st_item[4])
            def_name = raw_name[lang] if isinstance(raw_name, dict) else str(raw_name)
            def_dist = tx["dist_norm"] if d_code == "norm" else tx["dist_pow"]
        else:
            def_name, def_cap, def_dist, def_cv, def_wip = f"{tx['stage_def']} {i+1}", 10.0, tx["dist_norm"], 20, 5.0
        name = c1.text_input(f"n_{i}", value=def_name, key=f"name_{cfg_tag}_{lang}_{i}", label_visibility="collapsed")
        cap = c2.number_input(f"c_{i}", 0.5, 1000.0, def_cap, 0.5, key=f"cap_{cfg_tag}_{i}", label_visibility="collapsed")
        dist = c3.selectbox(f"d_{i}", dist_opts, index=dist_opts.index(def_dist), key=f"dist_{cfg_tag}_{lang}_{i}", label_visibility="collapsed")
        cv_p = c4.number_input(f"v_{i}", 0, 100, def_cv, 5, key=f"cv_{cfg_tag}_{i}", label_visibility="collapsed")
        init_wip = c5.number_input(f"w_{i}", 0.0, 10000.0, def_wip, 1.0, key=f"wip_{cfg_tag}_{i}", label_visibility="collapsed")
        is_pow = (dist == tx["dist_pow"])
        stages_data.append({"index": i, "name": name, "capacity": cap, "is_pow": is_pow, "cv": cv_p / 100.0, "init_wip": init_wip})

# Формируем JSON-файл текущих настроек пользователя и помещаем кнопку скачивания в боковую панель
export_payload = {
    "one_piece": is_one_piece, "demand": demand, "buffer": buffer_target,
    "margin": throughput_per_unit, "opex": fixed_opex, "hold": holding_cost_rate, "rope": rope_cost_per_hour,
    "stages": [[s["name"], s["capacity"], "pow" if s["is_pow"] else "norm", int(round(s["cv"] * 100)), s["init_wip"]] for s in stages_data]
}
save_slot.download_button(
    label=tx["btn_save_cfg"],
    data=json.dumps(export_payload, ensure_ascii=False, indent=2),
    file_name=f"toc_model_{datetime.now().strftime('%Y%m%d_%H%M')}.json",
    mime="application/json",
    use_container_width=True
)

bottleneck = min(stages_data, key=lambda x: x["capacity"])
bn_idx, bn_name, bn_cap = bottleneck["index"], bottleneck["name"], bottleneck["capacity"]
max_stage_cap = max(s["capacity"] for s in stages_data)

dyn_sub_steps = min(200, max(1, int(np.ceil(max_stage_cap)))) if is_one_piece else 1
dyn_dt = 1.0 / dyn_sub_steps
pure_cycle_time = sum(1.0 / s["capacity"] for s in stages_data)
total_init_wip = sum(s["init_wip"] for s in stages_data)
mode_label = tx["m_op_lbl"].format(dt=f"{dyn_dt * 60:.1f}", steps=dyn_sub_steps) if is_one_piece else tx["m_batch_lbl"]

st.info(tx["bn_banner"].format(bn=bn_name, cap=bn_cap, mode=mode_label, wip=f"{total_init_wip:.0f}", ct=fmt_hm(pure_cycle_time)))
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
            cap, cv, is_pow, rng = stages_data[i]["capacity"], stages_data[i]["cv"], stages_data[i]["is_pow"], rngs[i]
            if not is_pow:
                hourly_raw_caps[i] = max(0.0, rng.normal(cap, cap * cv))
            else:
                hourly_raw_caps[i] = (cap / (rng.pareto(1.5) + 2.0)) if rng.random() < (cv * 0.25) else max(0.0, rng.normal(cap, cap * cv * 0.5))
        hr_bn_out, hr_shipments, hr_holding = 0.0, 0.0, 0.0
        for _ in range(sub_steps):
            cur_buf = float(np.sum(wips[:bn_idx + 1]))
            local_bn_wip = float(wips[bn_idx])
            if use_dbr:
                # Учет как общего буфера перед Барабаном, так и локального страхового задела прямо перед узким местом
                global_deficit = max(0.0, buffer_target - cur_buf)
                local_deficit = max(0.0, bn_cap - local_bn_wip) if bn_idx > 0 else 0.0
                rope_rate = prev_bn_rate + max(global_deficit, local_deficit)
                arrivals_rate = min(demand, rope_rate)
            else:
                arrivals_rate = demand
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
            "t": hr + 1, "WIP": tot_wip_end, "Buf": buf_bn_end, "Out": hr_bn_out,
            "Ship": hr_shipments, "Hold": hr_holding, "Profit": net_profit, "LT": lead_time
        })
    return pd.DataFrame(history), total_holding_loss, lost_bn_units

df_chaos, hold_loss_chaos, lost_u_chaos = run_simulation(False, hours, dyn_sub_steps)
df_toc, hold_loss_toc, lost_u_toc = run_simulation(True, hours, dyn_sub_steps)

p_chaos, p_toc = df_chaos["Profit"].iloc[-1], df_toc["Profit"].iloc[-1]
diff_p = p_toc - p_chaos

# Устойчивый средний Lead Time по второй половине горизонта (после выхода системы из стартового переходного режима)
half_idx = max(0, len(df_toc) // 2)
lt_chaos = float(df_chaos["LT"].iloc[half_idx:].mean())
lt_toc = float(df_toc["LT"].iloc[half_idx:].mean())
diff_lt = lt_toc - lt_chaos
cur_sym = tx["cur"]

def fmt_money(val: float) -> str:
    return f"{val:,.0f} {cur_sym}".replace(",", " ")

k1, k2, k3, k4 = st.columns(4)
k1.metric(tx["k1"], fmt_money(p_toc), delta=tx["k1_d"].format(val=fmt_money(diff_p)))
k2.metric(tx["k2"], fmt_money(hold_loss_toc), delta=tx["k2_d"].format(val=fmt_money(hold_loss_toc - hold_loss_chaos)), delta_color="inverse")
k3.metric(tx["k3"], fmt_hm(pure_cycle_time))
k4.metric(tx["k4"], fmt_hm(lt_toc), delta=tx["k4_d"].format(val=fmt_hm(diff_lt)), delta_color="inverse")

tab1, tab2, tab3, tab4 = st.tabs([tx["tab1"], tx["tab2"], tx["tab3"], tx["tab4"]])

with tab1:
    fig1 = go.Figure()
    fig1.add_trace(go.Scatter(x=df_toc["t"], y=df_toc["Profit"], name=tx["g1_toc"], line=dict(color="#10B981", width=3), fill="tozeroy", fillcolor="rgba(16, 185, 129, 0.08)"))
    fig1.add_trace(go.Scatter(x=df_chaos["t"], y=df_chaos["Profit"], name=tx["g1_ch"], line=dict(color="#EF4444", width=2.5, dash="dash")))
    fig1.update_layout(title=f"{tx['g1_title']} ({cur_sym})", template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15))
    st.plotly_chart(fig1, use_container_width=True)

with tab2:
    c_left, c_right = st.columns(2)
    with c_left:
        fig_lt = go.Figure()
        fig_lt.add_trace(go.Scatter(x=df_chaos["t"], y=df_chaos["LT"], name=tx["g2_ch"], line=dict(color="#EF4444", width=2.5, dash="dash")))
        fig_lt.add_trace(go.Scatter(x=df_toc["t"], y=df_toc["LT"], name=tx["g2_toc"], line=dict(color="#2563EB", width=3), fill="tozeroy", fillcolor="rgba(37, 99, 235, 0.08)"))
        fig_lt.add_hline(y=pure_cycle_time, line_dash="solid", line_color="#10B981", annotation_text=tx["g2_ct"].format(ct=fmt_hm(pure_cycle_time)))
        fig_lt.update_layout(title=tx["g2_title"], template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15), legend=dict(orientation="h", y=1.02))
        st.plotly_chart(fig_lt, use_container_width=True)
    with c_right:
        fig_buf = go.Figure()
        fig_buf.add_trace(go.Scatter(x=df_chaos["t"], y=df_chaos["WIP"], name=tx["g3_wch"], line=dict(color="#F59E0B", width=2.5)))
        fig_buf.add_trace(go.Scatter(x=df_toc["t"], y=df_toc["WIP"], name=tx["g3_wtoc"], line=dict(color="#2563EB", width=2.5, dash="dot")))
        fig_buf.add_trace(go.Scatter(x=df_toc["t"], y=df_toc["Buf"], name=tx["g3_buf"], line=dict(color="#0D9488", width=3), fill="tozeroy", fillcolor="rgba(13, 148, 136, 0.1)"))
        fig_buf.add_hline(y=buffer_target, line_dash="dash", line_color="#EF4444", annotation_text=tx["g3_tgt"].format(buf=f"{buffer_target:.0f}"))
        fig_buf.update_layout(title=tx["g3_title"], template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15), legend=dict(orientation="h", y=1.02))
        st.plotly_chart(fig_buf, use_container_width=True)


with tab3:
    mean_bn = df_toc["Out"].mean()
    mr = df_toc["Out"].diff().abs().mean()
    ucl, lcl = mean_bn + 2.66 * mr, max(0.0, mean_bn - 2.66 * mr)
    fig3 = go.Figure()
    fig3.add_trace(go.Scatter(x=df_toc["t"], y=df_toc["Out"], name=tx["g4_out"], line=dict(color="#1E3A8A", width=2)))
    fig3.add_hline(y=ucl, line_dash="dot", line_color="#EF4444", annotation_text="UCL")
    fig3.add_hline(y=mean_bn, line_dash="solid", line_color="#10B981", annotation_text="CL")
    fig3.add_hline(y=lcl, line_dash="dot", line_color="#EF4444", annotation_text="LCL")
    fig3.update_layout(title=tx["g4_title"].format(bn=bn_name), template="plotly_white", hovermode="x unified", height=360, margin=dict(l=15, r=15, t=45, b=15))
    st.plotly_chart(fig3, use_container_width=True)

with tab4:
    ca1, ca2 = st.columns(2)
    with ca1:
        st.markdown(tx["ab_h1"])
        st.markdown(tx["ab_t1"])
    with ca2:
        st.markdown(tx["ab_h2"])
        st.markdown(tx["ab_t2"])
st.subheader(tx["dmn_hdr"])
# --- ТРИАДА ГОЛДРАТТА (THROUGHPUT ACCOUNTING: T / I / OE) ---
total_T_toc = float(df_toc["Ship"].sum()) * throughput_per_unit
total_T_chaos = float(df_chaos["Ship"].sum()) * throughput_per_unit
total_OE_toc = (fixed_opex + rope_cost_per_hour) * hours
end_wip_toc = float(df_toc["WIP"].iloc[-1])

TRIAD_TEXT = {
    "РУС": (
        f"📊 **Триада Учета прохода (TOC):** Совокупный Проход (**T**) = **{fmt_money(total_T_toc)}** (против {fmt_money(total_T_chaos)} без Каната) • "
        f"Запасы в НЗП на финише (**I**) = **{end_wip_toc:.1f} ед.** (потери на заморозке: **{fmt_money(hold_loss_toc)}**) • "
        f"Операционные расходы (**OE**) = **{fmt_money(total_OE_toc)}**."
    ),
    "EN": (
        f"📊 **Throughput Accounting Triad (TOC):** Total Throughput (**T**) = **{fmt_money(total_T_toc)}** (vs {fmt_money(total_T_chaos)} without Rope) • "
        f"Ending WIP Inventory (**I**) = **{end_wip_toc:.1f} units** (holding cost: **{fmt_money(hold_loss_toc)}**) • "
        f"Operating Expenses (**OE**) = **{fmt_money(total_OE_toc)}**."
    ),
    "中文": (
        f"📊 **约束理论有效产出三要素 (TOC)：** 总有效产出 (**T**) = **{fmt_money(total_T_toc)}** (无绳子控制为 {fmt_money(total_T_chaos)}) • "
        f"期末在制品库存 (**I**) = **{end_wip_toc:.1f} 件** (持有成本：**{fmt_money(hold_loss_toc)}**) • "
        f"运营费用 (**OE**) = **{fmt_money(total_OE_toc)}**。"
    )
}
st.markdown(TRIAD_TEXT[lang])

avg_shipments = df_toc["Ship"].mean()
avg_holding_cost = df_toc["Hold"].mean()
total_hourly_burn = fixed_opex + rope_cost_per_hour + avg_holding_cost
real_breakeven_units = total_hourly_burn / throughput_per_unit
lost_throughput_rub = lost_u_toc * throughput_per_unit
init_before_bn = sum(s["init_wip"] for s in stages_data[:bn_idx + 1])

dmn_notes = []
dmn_notes.append(TRIAD_TEXT[lang].replace("**", ""))  # <-- ВОТ ЭТУ ОДНУ СТРОКУ ДОБАВЬТЕ СЮДА
if p_toc < 0:
    max_safe_opex = max(0.0, (avg_shipments * throughput_per_unit - avg_holding_cost - rope_cost_per_hour) * 0.9)
    rec_cap = max(bn_cap * 1.15, real_breakeven_units * 1.1)
    v1 = tx["dmn_loss"].format(h=hours, p=fmt_money(p_toc), burn=fmt_money(total_hourly_burn), be=f"{real_breakeven_units:.1f}", act=f"{avg_shipments:.1f}", bn=bn_name, rcap=f"{rec_cap:.1f}", ropex=fmt_money(max_safe_opex))
    st.error(v1)
    dmn_notes.append(v1.replace("**", ""))
else:
    v1 = tx["dmn_win"].format(h=hours, p=fmt_money(p_toc), diff=fmt_money(diff_p), hsav=fmt_money(hold_loss_chaos - hold_loss_toc))
    st.success(v1)
    dmn_notes.append(v1.replace("**", ""))

# Динамический экономический порог (Учет прохода): сравниваем упущенный Проход T со стоимостью расширения буфера
added_buf_units = max(1.0, buffer_target * 0.3)
added_buffer_cost = added_buf_units * holding_cost_rate * hours

if bn_idx > 0 and lost_throughput_rub > added_buffer_cost and lost_u_toc > 0.5:
    v2 = tx["dmn_buf"].format(
        bn=bn_name, lu=f"{lost_u_toc:.1f}", lrub=fmt_money(lost_throughput_rub),
        nbuf=f"{buffer_target + added_buf_units:.0f}", bcost=fmt_money(added_buffer_cost),
        bnet=fmt_money(lost_throughput_rub - added_buffer_cost)
    )
    st.warning(v2)
    dmn_notes.append(v2.replace("**", ""))


if init_before_bn > buffer_target:
    v3 = tx["dmn_wip"].format(iwip=f"{init_before_bn:.0f}", buf=f"{buffer_target:.0f}", hloss=fmt_money(hold_loss_toc), ltc=fmt_hm(lt_chaos), ltt=fmt_hm(lt_toc))
    st.info(v3)
    dmn_notes.append(v3.replace("**", ""))

# --- ГЕНЕРАЦИЯ ОТЧЕТА (ТОЛЬКО ДЛЯ PRO-ДОСТУПА) ---
# Укажите ниже вашу ссылку на Boosty, Telegram или Яндекс Форму:
PAYMENT_URL = "mailto:custom.pan@gmail.com."

is_pro = check_pro_key(access_key)

if is_pro:
    rows_html = "".join([
        f"<tr><td>{s['name']}</td><td>{s['capacity']}</td><td>{int(round(s['cv']*100))}%</td><td>{'Power Law' if s['is_pow'] else 'SPC Normal'}</td><td>{s['init_wip']}</td></tr>"
        for s in stages_data
    ])
    notes_html = "".join([f"<p style='background:#f8fafc;padding:10px;border-left:4px solid #1e3a8a;'>{n}</p>" for n in dmn_notes])
    report_html = f"""<!DOCTYPE html><html><head><meta charset='utf-8'><title>TOC & SPC Report</title>
    <style>body{{font-family:Arial,sans-serif;color:#1e293b;max-width:850px;margin:20px auto;line-height:1.5}}
    table{{width:100%;border-collapse:collapse;margin:15px 0}}th,td{{border:1px solid #cbd5e1;padding:8px;text-align:left}}
    th{{background:#0f172a;color:#fff}}.kpi{{display:flex;gap:15px;margin:15px 0}}.card{{flex:1;border:1px solid #cbd5e1;padding:12px;border-radius:8px}}</style></head>
    <body><h1>{tx['title']}</h1><p><b>Date:</b> {datetime.now().strftime('%Y-%m-%d %H:%M')} | <b>Horizon:</b> {hours} h | <b>Drum:</b> {bn_name} ({bn_cap})</p>
    <div class='kpi'><div class='card'><b>{tx['k1']}</b><br><span style='font-size:20px'>{fmt_money(p_toc)}</span></div>
    <div class='card'><b>{tx['k2']}</b><br><span style='font-size:20px'>{fmt_money(hold_loss_toc)}</span></div>
    <div class='card'><b>{tx['k3']}</b><br><span style='font-size:20px'>{fmt_hm(pure_cycle_time)}</span></div>
    <div class='card'><b>{tx['k4']}</b><br><span style='font-size:20px'>{fmt_hm(lt_toc)}</span></div></div>
    <h3>{tx['arch']}</h3><table><tr><th>{tx['col_name']}</th><th>{tx['col_cap']}</th><th>{tx['col_cv']}</th><th>{tx['col_dist']}</th><th>{tx['col_wip']}</th></tr>{rows_html}</table>
    <h3>{tx['dmn_hdr']}</h3>{notes_html}<hr><small>Generated by TOC & SPC Stress-Test Simulator. Informational purposes only (As Is).</small></body></html>"""

    st.download_button(
        label=tx["btn_rep"],
        data=report_html,
        file_name=f"TOC_SPC_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.html",
        mime="text/html"
    )
else:
    pro_promo = {
        "РУС": (
            "🔒 **Выгрузка управленческого отчета (HTML/PDF) и прогноз до 1000 часов доступны в расширенном режиме.**\n\n"
            "📩 Для получения бесплатного тестового ключа доступа напишите на почту: **`custom.pan@gmail.com`** (или нажмите кнопку ниже).",
            "✉️ Запросить тестовый ключ по почте"
        ),
        "EN": (
            "🔒 **Management Report Export (HTML/PDF) & 1000-hour horizon are available in Extended Mode.**\n\n"
            "📩 To request a free trial access key, email **`custom.pan@gmail.com`** or click the button below.",
            "✉️ Request Free Trial Key via Email"
        ),
        "中文": (
            "🔒 **管理分析报告导出 (HTML/PDF) 及 1000 小时仿真周期仅限扩展版使用。**\n\n"
            "📩 如需申请免费试用密钥，请发送邮件至 **`custom.pan@gmail.com`** 或点击下方按钮。",
            "✉️ 通过邮件申请免费试用密钥"
        )
    }

    promo_txt, btn_txt = pro_promo[lang]
    st.info(promo_txt)
    st.link_button(btn_txt, PAYMENT_URL)

DISCLAIMER = {
    "РУС": (
        "⚖️ Правовая информация и ограничение ответственности (Disclaimer)",
        "1. **Информационно-аналитический характер.** Все расчёты, графики и управленческие рекомендации (включая матрицу DMN), формируемые данным симулятором, носят исключительно справочный, образовательный и моделирующий характер. Они не являются индивидуальной финансовой, инвестиционной, бухгалтерской или юридической консультацией, а также публичной офертой.\n"
        "2. **Отказ от ответственности за решения пользователя.** Симулятор представляет собой математическую аппроксимацию бизнес-процессов на основе введённых пользователем допущений. Автор и правообладатель сервиса не несут ответственности за любые прямые или косвенные убытки, упущенную выгоду, кассовые разрывы или иные негативные последствия, возникшие в результате управленческих решений, принятых на основе результатов моделирования. Окончательную ответственность за бизнес-решения несёт исключительно пользователь.\n"
        "3. **Предоставление сервиса «как есть» (As Is).** Программное обеспечение предоставляется на условиях «как есть» без каких-либо прямых или подразумеваемых гарантий бесперебойной работы, отсутствия технических сбоев или полного соответствия модели индивидуальной специфике конкретного предприятия.\n"
        "4. **Конфиденциальность вводимых данных.** Вводимые вами производственные и финансовые показатели используются исключительно для расчёта в рамках вашей текущей сессии в браузере, не сохраняются в базах данных сервиса и не передаются третьим лицам."
    ),
    "EN": (
        "⚖️ Legal Information & Disclaimer",
        "1. **Informational & Analytical Nature.** All calculations, charts, and management recommendations (including the DMN matrix) generated by this simulator are for informational, educational, and modeling purposes only. They do not constitute personalized financial, investment, accounting, or legal advice, nor do they represent a public offer.\n"
        "2. **Limitation of Liability for User Decisions.** This simulator provides a mathematical approximation of business processes based on user-entered assumptions. The author and copyright holder shall not be liable for any direct or indirect damages, lost profits, cash gaps, or other adverse consequences arising from management decisions made based on the simulation results. The user assumes sole responsibility for all business decisions.\n"
        "3. **Provided «As Is».** The software is provided on an «as is» basis without any express or implied warranties of uninterrupted operation, absence of technical errors, or full alignment with the specific operational nuances of any particular enterprise.\n"
        "4. **Data Privacy.** Any operational and financial figures entered by the user are processed strictly within the current browser session, are not stored in the service's databases, and are never shared with third parties."
    ),
    "中文": (
        "⚖️ 法律声明与免责条款 (Disclaimer)",
        "1. **信息与分析性质。** 本仿真器生成的所有计算结果、图表及管理建议（包括 DMN 决策矩阵）仅供参考、教学及流程模拟之用，不构成任何形式的专业财务、投资、会计或法律建议，亦不构成商业要约。\n"
        "2. **用户决策责任限制。** 本工具基于用户输入的假设条件对业务流程进行数学近似模拟。对于用户依据仿真结果所作出的任何管理决策而导致的直接或间接损失、利润损失、资金链断裂或其他不利后果，作者及版权方概不承担任何法律责任，所有商业决策责任均由用户自行承担。\n"
        "3. **按「现状」提供服务 (As Is)。** 本软件按「现状」提供，不附带任何明示或暗示的担保，包括但不限于系统不间断运行、无技术故障或完全契合特定企业具体运营细节的保证。\n"
        "4. **输入数据保密性。** 用户输入的所有运营与财务数据仅在当前浏览器会话中用于实时计算，不会被保存至服务器数据库，亦不会向任何第三方披露。"
    )
}

st.markdown("---")
d_title, d_body = DISCLAIMER[lang]
with st.expander(d_title, expanded=False):
    st.markdown(d_body)
