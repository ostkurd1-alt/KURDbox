"""
KURDOST Interactive Dashboard
Beautiful, user-friendly interface for managing API keys and monitoring system health
Built with Streamlit for simplicity and beauty
"""

import streamlit as st
import requests
import json
from datetime import datetime, timedelta
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px

# ─── Configuration ───
API_BASE = "http://localhost:8000/api/v1"
st.set_page_config(
    page_title="KURDOST Dashboard",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS for beautification ───
st.markdown("""
<style>
    body {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }
    h1 {
        color: #667eea;
        text-align: center;
        margin-bottom: 30px;
    }
    .success { color: #28a745; }
    .warning { color: #ffc107; }
    .danger { color: #dc3545; }
    .info { color: #17a2b8; }
</style>
""", unsafe_allow_html=True)


# ─── Session State Management ───
if "token" not in st.session_state:
    st.session_state.token = None
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False


# ─── Helper Functions ───
def get_token():
    """Get or create JWT token"""
    try:
        response = requests.post(f"{API_BASE}/auth/demo-token")
        if response.status_code == 200:
            token_data = response.json()
            st.session_state.token = token_data.get("access_token")
            st.session_state.authenticated = True
            return st.session_state.token
    except Exception as e:
        st.error(f"❌ خطأ في الاتصال: {e}")
    return None


def make_request(method, endpoint, data=None):
    """Make API request with authentication"""
    if not st.session_state.token:
        get_token()
    
    headers = {
        "Authorization": f"Bearer {st.session_state.token}",
        "Content-Type": "application/json"
    }
    
    try:
        url = f"{API_BASE}{endpoint}"
        if method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers)
        elif method == "PATCH":
            response = requests.patch(url, json=data, headers=headers)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers)
        
        return response
    except Exception as e:
        st.error(f"❌ خطأ: {e}")
        return None


def format_status(status):
    """Format provider status with emoji and color"""
    status_map = {
        "active": ("✅ نشط", "success"),
        "limited": ("⚠️ محدود", "warning"),
        "cooldown": ("🔄 في انتظار", "info"),
        "inactive": ("❌ معطّل", "danger"),
    }
    text, color = status_map.get(status, (status, "info"))
    return f"<span class='{color}'>{text}</span>"


# ═══════════════════════════════════════════════════════════════════════════
# ─── MAIN APP ───
# ═══════════════════════════════════════════════════════════════════════════

st.title("🚀 KURDOST API Orchestrator")
st.markdown("**لوحة التحكم الذكية لإدارة مفاتيح الـ API عبر مزودين متعددين**")

# ─── Sidebar Navigation ───
st.sidebar.title("📋 القائمة الرئيسية")
page = st.sidebar.radio(
    "اختر الصفحة:",
    ["📊 لوحة التحكم", "🔑 إدارة المفاتيح", "📈 الإحصائيات", "📝 السجل", "⚙️ الإعدادات"],
    help="انتقل بين صفحات التطبيق"
)

# Ensure authentication
if not st.session_state.authenticated:
    with st.spinner("🔐 جاري الاتصال بالخادم..."):
        get_token()

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 1: Dashboard (الصفحة الرئيسية)
# ═══════════════════════════════════════════════════════════════════════════
if page == "📊 لوحة التحكم":
    st.header("📊 لوحة التحكم الرئيسية")
    
    # Get health status
    health_response = make_request("GET", "/health")
    stats_response = make_request("GET", "/stats")
    
    col1, col2, col3, col4 = st.columns(4)
    
    if health_response and health_response.status_code == 200:
        health_data = health_response.json()
        
        with col1:
            st.metric(
                "🟢 المزودون النشطون",
                f"{health_data['active_providers']}/{health_data['total_providers']}",
                help="عدد المزودين الجاهزين للعمل الآن"
            )
        
        with col2:
            st.metric(
                "📡 الحالة العامة",
                health_data['status'].upper(),
                help="حالة الخادم الحالية"
            )
    
    if stats_response and stats_response.status_code == 200:
        stats_data = stats_response.json()
        
        with col3:
            st.metric(
                "✅ نسبة النجاح",
                f"{stats_data.get('success_rate', 0):.1f}%",
                help="نسبة الطلبات الناجحة"
            )
        
        with col4:
            st.metric(
                "⚡ متوسط التأخير",
                f"{stats_data.get('avg_latency_ms', 0):.0f}ms",
                help="متوسط سرعة الاستجابة"
            )
    
    st.divider()
    
    # Main stats
    if stats_data:
        col_left, col_right = st.columns(2)
        
        with col_left:
            st.subheader("📊 إجمالي الطلبات")
            total = stats_data.get('total_requests', 0)
            success = stats_data.get('successful', 0)
            failed = stats_data.get('failed', 0)
            
            fig = go.Figure(data=[
                go.Bar(
                    x=['✅ نجح', '❌ فشل'],
                    y=[success, failed],
                    marker=dict(color=['#28a745', '#dc3545']),
                    text=[success, failed],
                    textposition='auto',
                )
            ])
            fig.update_layout(
                title=f"إجمالي: {total} طلب",
                xaxis_title="الحالة",
                yaxis_title="عدد الطلبات",
                height=300,
                showlegend=False,
                template="plotly_white"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col_right:
            st.subheader("📈 الأداء")
            
            # Create performance gauge
            fig = go.Figure(go.Indicator(
                mode="gauge+number+delta",
                value=stats_data.get('success_rate', 0),
                title={'text': "نسبة النجاح (%)"},
                domain={'x': [0, 1], 'y': [0, 1]},
                gauge={
                    'axis': {'range': [0, 100]},
                    'bar': {'color': "darkblue"},
                    'steps': [
                        {'range': [0, 50], 'color': "#ffcccc"},
                        {'range': [50, 80], 'color': "#ffffcc"},
                        {'range': [80, 100], 'color': "#ccffcc"}],
                    'threshold': {
                        'line': {'color': "red", 'width': 4},
                        'thickness': 0.75,
                        'value': 90}
                }
            ))
            fig.update_layout(height=300, template="plotly_white")
            st.plotly_chart(fig, use_container_width=True)
    
    st.divider()
    
    # Provider Overview
    st.subheader("🔧 حالة المزودين")
    providers_response = make_request("GET", "/providers")
    
    if providers_response and providers_response.status_code == 200:
        providers = providers_response.json()
        
        if providers:
            # Create provider cards
            cols = st.columns(min(3, len(providers)))
            for idx, provider in enumerate(providers[:6]):
                with cols[idx % 3]:
                    st.markdown(f"""
                    <div style='background: #f0f2f6; padding: 15px; border-radius: 10px; margin: 10px 0;'>
                        <h4>{provider['name']}</h4>
                        <p><b>الحالة:</b> {format_status(provider['status'])}</p>
                        <p><b>الأولوية:</b> {provider['priority']}</p>
                        <p><b>الطلبات اليوم:</b> {provider['requests_today']}</p>
                        <p><b>متوسط التأخير:</b> {provider['avg_latency_ms']:.0f}ms</p>
                        <p><b>معدل الفشل:</b> {provider['failures']}</p>
                    </div>
                    """, unsafe_allow_html=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 2: Key Management (إدارة المفاتيح)
# ═══════════════════════════════════════════════════════════════════════════
elif page == "🔑 إدارة المفاتيح":
    st.header("🔑 إدارة مفاتيح API")
    
    # Tabs for different actions
    tab1, tab2, tab3 = st.tabs(["📋 قائمة المفاتيح", "➕ إضافة مفتاح جديد", "🔧 تحديث مفتاح"])
    
    # Tab 1: List providers
    with tab1:
        st.subheader("جميع المزودين والمفاتيح المسجلة")
        
        providers_response = make_request("GET", "/providers")
        if providers_response and providers_response.status_code == 200:
            providers = providers_response.json()
            
            # Create DataFrame
            if providers:
                df_data = []
                for p in providers:
                    df_data.append({
                        "🏢 المزود": p['name'],
                        "📋 المعرف": p['id'][:8] + "..." if len(p['id']) > 8 else p['id'],
                        "🌐 الرابط الأساسي": p['base_url'],
                        "🔑 المفتاح": "****" + p['api_key'][-4:] if p['api_key'] else "بدون",
                        "⚖️ الأولوية": p['priority'],
                        "📊 الوزن": p['weight'],
                        "🟢 الحالة": p['status'],
                        "📈 الطلبات": p['requests_today'],
                    })
                
                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Action buttons
                st.divider()
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    if st.button("🔄 تحديث المعلومات"):
                        st.rerun()
                
                with col2:
                    if st.button("🔄 إعادة تعيين الحصص"):
                        reset_response = make_request("POST", "/admin/reset-quotas")
                        if reset_response and reset_response.status_code == 200:
                            st.success("✅ تم إعادة تعيين الحصص بنجاح!")
                        else:
                            st.error("❌ فشل إعادة التعيين")
                
                with col3:
                    if st.button("📥 تحديث الصفحة"):
                        st.cache_data.clear()
                        st.rerun()
            else:
                st.info("لا توجد مفاتيح مسجلة حالياً")
    
    # Tab 2: Add new provider
    with tab2:
        st.subheader("إضافة مزود جديد")
        
        with st.form("add_provider_form"):
            name = st.text_input("اسم المزود (مثل: Groq, OpenAI)", placeholder="Groq")
            base_url = st.text_input("الرابط الأساسي", placeholder="https://api.groq.com/openai/v1")
            api_key = st.text_input("المفتاح (API Key)", type="password")
            models = st.text_area("النماذج (مفصولة بفاصلة)", placeholder="llama3-8b-8192, llama3-70b-8192")
            priority = st.slider("الأولوية (1-10)", 1, 10, 5)
            weight = st.slider("الوزن (المضاعف)", 0.5, 3.0, 1.0, step=0.1)
            daily_quota = st.number_input("الحصة اليومية (0 = بدون حد)", 0, step=1000)
            
            submit = st.form_submit_button("➕ إضافة المزود", use_container_width=True)
            
            if submit:
                if name and base_url and api_key:
                    payload = {
                        "name": name,
                        "base_url": base_url,
                        "api_key": api_key,
                        "models": [m.strip() for m in models.split(",")],
                        "priority": priority,
                        "weight": weight,
                        "daily_quota": daily_quota,
                    }
                    
                    response = make_request("POST", "/providers", payload)
                    if response and response.status_code == 200:
                        st.success("✅ تم إضافة المزود بنجاح!")
                        st.rerun()
                    else:
                        st.error("❌ فشل في إضافة المزود")
                else:
                    st.error("⚠️ الرجاء ملء جميع الحقول المطلوبة")
    
    # Tab 3: Update provider
    with tab3:
        st.subheader("تحديث مزود موجود")
        
        providers_response = make_request("GET", "/providers")
        if providers_response and providers_response.status_code == 200:
            providers = providers_response.json()
            
            if providers:
                provider_names = {p['id']: p['name'] for p in providers}
                selected_id = st.selectbox(
                    "اختر المزود للتحديث",
                    options=list(provider_names.keys()),
                    format_func=lambda x: provider_names[x]
                )
                
                if selected_id:
                    selected_provider = next(p for p in providers if p['id'] == selected_id)
                    
                    with st.form("update_provider_form"):
                        priority = st.slider("الأولوية الجديدة", 1, 10, selected_provider['priority'])
                        weight = st.slider("الوزن الجديد", 0.5, 3.0, selected_provider['weight'])
                        status = st.selectbox("الحالة", ["active", "inactive"])
                        
                        col1, col2, col3 = st.columns(3)
                        
                        with col1:
                            if st.form_submit_button("✅ تفعيل"):
                                response = make_request("POST", f"/providers/{selected_id}/enable")
                                if response and response.status_code == 200:
                                    st.success("✅ تم التفعيل!")
                        
                        with col2:
                            if st.form_submit_button("❌ تعطيل"):
                                response = make_request("POST", f"/providers/{selected_id}/disable")
                                if response and response.status_code == 200:
                                    st.success("✅ تم التعطيل!")
                        
                        with col3:
                            if st.form_submit_button("💾 حفظ التعديلات"):
                                payload = {"priority": priority, "weight": weight}
                                response = make_request("PATCH", f"/providers/{selected_id}", payload)
                                if response and response.status_code == 200:
                                    st.success("✅ تم الحفظ!")
                                    st.rerun()

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 3: Statistics (الإحصائيات)
# ═══════════════════════════════════════════════════════════════════════════
elif page == "📈 الإحصائيات":
    st.header("📈 إحصائيات الأداء")
    
    stats_response = make_request("GET", "/stats")
    
    if stats_response and stats_response.status_code == 200:
        stats_data = stats_response.json()
        
        # Summary row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("📊 إجمالي الطلبات", stats_data.get('total_requests', 0))
        with col2:
            st.metric("✅ الناجحة", stats_data.get('successful', 0))
        with col3:
            st.metric("❌ الفاشلة", stats_data.get('failed', 0))
        with col4:
            st.metric("📈 نسبة النجاح", f"{stats_data.get('success_rate', 0):.1f}%")
        
        st.divider()
        
        # Detailed provider stats
        st.subheader("🔧 إحصائيات كل مزود")
        
        providers_stats = stats_data.get('providers', {})
        
        if providers_stats:
            provider_data = []
            for provider_id, pstats in providers_stats.items():
                provider_data.append({
                    "🏢 المزود": provider_id,
                    "📊 الطلبات": pstats.get('total_requests', 0),
                    "✅ النجاح": pstats.get('successful', 0),
                    "❌ الفشل": pstats.get('failed', 0),
                    "⚡ متوسط التأخير (ms)": f"{pstats.get('avg_latency_ms', 0):.0f}",
                    "📈 معدل النجاح": f"{pstats.get('success_rate', 0):.1f}%",
                })
            
            df = pd.DataFrame(provider_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        
        st.divider()
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            # Success vs Failure pie chart
            fig = go.Figure(data=[go.Pie(
                labels=['✅ نجح', '❌ فشل'],
                values=[
                    stats_data.get('successful', 0),
                    stats_data.get('failed', 0)
                ],
                marker=dict(colors=['#28a745', '#dc3545']),
                hole=0.3
            )])
            fig.update_layout(title="توزيع النتائج", height=400)
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Latency over providers
            if providers_stats:
                provider_names = list(providers_stats.keys())
                latencies = [providers_stats[p].get('avg_latency_ms', 0) for p in provider_names]
                
                fig = go.Figure(data=[
                    go.Bar(x=provider_names, y=latencies, marker_color='#667eea')
                ])
                fig.update_layout(
                    title="متوسط التأخير لكل مزود",
                    xaxis_title="المزود",
                    yaxis_title="التأخير (ms)",
                    height=400
                )
                st.plotly_chart(fig, use_container_width=True)

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 4: Logs (السجل)
# ═══════════════════════════════════════════════════════════════════════════
elif page == "📝 السجل":
    st.header("📝 سجل الطلبات والعمليات")
    
    col1, col2 = st.columns(2)
    
    with col1:
        limit = st.slider("عدد السجلات المعروضة", 5, 100, 20)
    
    with col2:
        st.write("")  # spacing
    
    history_response = make_request("GET", f"/history?limit={limit}")
    
    if history_response and history_response.status_code == 200:
        history = history_response.json()
        
        if history:
            # Create detailed table
            history_data = []
            for record in history:
                history_data.append({
                    "🏢 المزود": record.get('provider_id', 'N/A'),
                    "📝 النموذج": record.get('model', 'N/A'),
                    "📊 التوكنات": record.get('tokens_used', 0),
                    "⚡ التأخير (ms)": f"{record.get('latency_ms', 0):.0f}",
                    "✅ النتيجة": "✅ نجح" if record.get('success') else "❌ فشل",
                    "📅 الوقت": record.get('timestamp', 'N/A')[:19],
                })
            
            df = pd.DataFrame(history_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("لا توجد سجلات حالياً")

# ═══════════════════════════════════════════════════════════════════════════
# PAGE 5: Settings (الإعدادات)
# ═══════════════════════════════════════════════════════════════════════════
elif page == "⚙️ الإعدادات":
    st.header("⚙️ الإعدادات والخيارات")
    
    st.subheader("🔧 إعدادات النظام")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.write("**معلومات الخادم:**")
        st.code(f"""
API Base: {API_BASE}
Version: 1.0.0
Status: Running
        """)
    
    with col2:
        st.write("**معلومات الاتصال:**")
        if st.session_state.authenticated:
            st.success("✅ متصل بالخادم")
            if st.button("🔄 تحديث الاتصال"):
                st.session_state.token = None
                get_token()
                st.success("✅ تم تحديث الاتصال!")
        else:
            st.error("❌ غير متصل")
            if st.button("🔗 الاتصال بالخادم"):
                get_token()
                st.rerun()
    
    st.divider()
    
    st.subheader("🛠️ العمليات المتقدمة")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("🔄 إعادة تعيين جميع الحصص", use_container_width=True):
            response = make_request("POST", "/admin/reset-quotas")
            if response and response.status_code == 200:
                st.success("✅ تم إعادة التعيين بنجاح!")
            else:
                st.error("❌ فشلت العملية")
    
    with col2:
        if st.button("🔍 فحص صحة النظام", use_container_width=True):
            health = make_request("GET", "/health")
            if health and health.status_code == 200:
                st.success("✅ النظام سليم")
                st.json(health.json())
            else:
                st.error("❌ النظام يحتاج فحص")
    
    with col3:
        if st.button("🔄 إعادة تحميل الصفحة", use_container_width=True):
            st.rerun()
    
    st.divider()
    
    st.subheader("📋 معلومات إضافية")
    
    with st.expander("ℹ️ عن KURDOST"):
        st.markdown("""
        **KURDOST Unified API Key Orchestrator**
        
        نظام ذكي لإدارة مفاتيح API عبر مزودين متعددين.
        
        ✨ **المميزات:**
        - 🧠 توجيه ذكي (Smart Routing)
        - 🔄 خاصية الفشل التلقائي (Failover)
        - 📊 مراقبة حية للأداء
        - 🔐 مصادقة آمنة (JWT)
        - 📈 إحصائيات مفصلة
        - 🚀 جاهز للإنتاج
        """)
    
    with st.expander("📞 الدعم والمساعدة"):
        st.markdown("""
        **للمساعدة والدعم:**
        
        1. تأكد من تشغيل الخادم: `python -m uvicorn main:app --reload`
        2. افتح: http://localhost:8000/docs للتوثيق التفصيلي
        3. راجع ملف INSTALLATION.md لمزيد من المعلومات
        """)


# ─── Footer ───
st.divider()
st.markdown("""
<div style='text-align: center; color: gray; font-size: 12px;'>
    <p>🚀 KURDOST Dashboard v1.0 | Made with ❤️ using Streamlit</p>
    <p>API Status: ✅ Online | Last Update: {}</p>
</div>
""".format(datetime.now().strftime("%Y-%m-%d %H:%M:%S")), unsafe_allow_html=True)
