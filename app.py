# 全国景区客流与评分可视化系统 完整全套无语法错误代码
import streamlit as st
import pandas as pd
import plotly.express as px
import matplotlib.pyplot as plt
import folium
from streamlit_folium import st_folium

# 解决中文乱码
plt.rcParams["font.family"] = "SimHei"
plt.rcParams["axes.unicode_minus"] = False

# 页面全局配置
st.set_page_config(
    page_title="全国景区客流与评分可视化",
    page_icon="🏞️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 读取CSV，严格匹配Excel列
df = pd.read_csv(
    "clean_scenic.csv",
    encoding="utf-8",
    usecols=[0,1,2,3,4,5,6,7,8,9],
    names=["名称","省/市/区","星级","评分","价格","销量","是否免费","坐标","经度","纬度"],
    skiprows=1
)
# 强制数值转换，过滤空坐标/空数据
df["评分"] = pd.to_numeric(df["评分"], errors="coerce")
df["销量"] = pd.to_numeric(df["销量"], errors="coerce")
df = df.dropna(subset=["评分","销量","经度","纬度"])

# 侧边栏导航
st.sidebar.header("🏞️ 系统功能导航")
page = st.sidebar.selectbox(
    "请选择功能页面",
    ["数据总览", "基础统计分析", "客流&口碑分析", "地理可视化", "免费/收费景区对比"]
)

# 省份筛选
province_list = df["省/市/区"].unique().tolist()
select_province = st.sidebar.multiselect(
    "筛选目标省份",
    province_list,
    default=province_list[:8]
)
filter_df = df[df["省/市/区"].isin(select_province)]

# ===================== 页面1：数据总览（开头必须是if，修复语法报错） =====================
if page == "数据总览":
    st.title("🏞️ 全国景区客流与评分可视化系统 — 数据总览")
    st.divider()

    col1, col2, col3, col4 = st.columns(4)
    total_num = len(filter_df)
    avg_score = round(filter_df["评分"].mean(), 2)
    total_flow = filter_df["销量"].sum()
    s_total = str(int(total_flow))
    flow_format = ""
    cnt = 0
    for c in reversed(s_total):
        flow_format = c + flow_format
        cnt += 1
        if cnt % 3 == 0 and cnt != len(s_total):
            flow_format = "," + flow_format
    free_count = len(filter_df[filter_df["是否免费"] == "是"])
    free_rate = round(free_count / total_num * 100, 1) if total_num != 0 else 0

    col1.metric(label="景区总数", value=total_num)
    col2.metric(label="平均评分", value=avg_score)
    col3.metric(label="总客流人次", value=flow_format)
    col4.metric(label="免费景区占比(%)", value=free_rate)

    st.divider()
    st.subheader("📋 景区原始数据预览")
    st.dataframe(filter_df, use_container_width=True, height=400)

    st.divider()
    st.subheader("📊 各省份景区总客流对比")
    prov_flow_df = filter_df.groupby("省/市/区", as_index=False)["销量"].sum()
    fig_prov = px.bar(
        prov_flow_df,
        x="省/市/区",
        y="销量",
        title="各省份景区客流总量分布图",
        labels={"销量": "总客流人次"},
        color_discrete_sequence=["#2E86AB"]
    )
    st.plotly_chart(fig_prov, use_container_width=True)

# ===================== 页面2：基础统计分析 =====================
elif page == "基础统计分析":
    st.title("📊 景区基础统计分析")
    st.divider()
    st.subheader("1. 游客评分分布情况")
    fig_score = px.histogram(
        filter_df,
        x="评分",
        nbins=15,
        title="全国景区游客评分分布直方图",
        color_discrete_sequence=["#A23B72"]
    )
    st.plotly_chart(fig_score, use_container_width=True)

    st.subheader("2. 景区星级结构占比")
    fig_star = px.pie(
        filter_df,
        names="星级",
        title="不同等级景区数量占比",
        hole=0.2
    )
    st.plotly_chart(fig_star, use_container_width=True)

    st.subheader("3. 各星级景区门票价格分布")
    fig_price = px.box(
        filter_df,
        x="星级",
        y="价格",
        title="不同星级景区票价箱线图",
        labels={"价格": "门票价格（元）"}
    )
    st.plotly_chart(fig_price, use_container_width=True)

# ===================== 页面3：客流&口碑分析 =====================
elif page == "客流&口碑分析":
    st.title("📈 景区客流与口碑关联分析")
    st.divider()
    st.subheader("1. 评分与客流相关性分析")
    fig_scatter = px.scatter(
        filter_df,
        x="评分",
        y="销量",
        hover_name="名称",
        title="景区评分 VS 客流散点图",
        labels={"销量": "客流人次"},
        color="星级"
    )
    st.plotly_chart(fig_scatter, use_container_width=True)

    col_left, col_right = st.columns(2)
    with col_left:
        st.subheader("2. TOP20 高客流景区")
        top_flow = filter_df.sort_values("销量", ascending=False).head(20)
        fig_flow = px.bar(top_flow, x="名称", y="销量", labels={"销量": "客流人次"})
        st.plotly_chart(fig_flow, use_container_width=True)
    with col_right:
        st.subheader("3. TOP20 高分景区")
        top_score = filter_df.sort_values("评分", ascending=False).head(20)
        fig_top_score = px.bar(top_score, x="名称", y="评分")
        st.plotly_chart(fig_top_score, use_container_width=True)

# ===================== 页面4：地理可视化（高德国内地图底图，无网络问题） =====================
elif page == "地理可视化":
    st.title("🗺️ 全国景区地理分布可视化")
    st.divider()
    st.info("💡 操作提示：点击地图标记，查看景区详细信息")

    if len(filter_df) == 0:
        st.warning("当前筛选条件下无景区数据，请调整省份筛选！")
    else:
        # 高德国内瓦片，国内网络正常加载地图底图
        china_map = folium.Map(
            location=[35, 105],
            zoom_start=3,
            tiles="https://webrd02.is.autonavi.com/appmaptile?lang=zh_cn&size=1&scale=1&style=7&x={x}&y={y}&z={z}",
            attr="© 高德地图"
        )
        # 循环添加景点标记
        for _, row in filter_df.iterrows():
            name = row["名称"]
            score = row["评分"]
            flow = int(row["销量"])
            lat = row["纬度"]
            lon = row["经度"]
            s_flow = str(flow)
            flow_str = ""
            for char in reversed(s_flow):
                flow_str = char + flow_str
                if len(flow_str) % 4 == 0 and len(flow_str) != len(s_flow):
                    flow_str = "," + flow_str
            popup_content = f"""
景区名称：{name}<br>
所属地区：{row['省/市/区']}<br>
景区星级：{row['星级']}<br>
综合评分：{score}<br>
客流人次：{flow_str}
            """
            folium.Marker(
                location=[lat, lon],
                popup=folium.Popup(popup_content, max_width=350),
                icon=folium.Icon(color="blue", icon="camera")
            ).add_to(china_map)
        st_folium(china_map, width=1000, height=600)

        # 顶部统计卡片
        st.divider()
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("当前景区总数", len(filter_df))
        with col2:
            max_flow_name = filter_df.loc[filter_df["销量"].idxmax(), "名称"]
            max_flow_num = filter_df["销量"].max()
            max_flow_str = f"{max_flow_num:,}"
            st.metric("最高客流景区", max_flow_name, max_flow_str)
        with col3:
            max_score_name = filter_df.loc[filter_df["评分"].idxmax(), "名称"]
            max_score_num = round(filter_df["评分"].max(), 1)
            st.metric("最高评分景区", max_score_name, f"{max_score_num} 分")
        with col4:
            avg_flow_num = int(filter_df["销量"].mean())
            avg_flow_str = f"{avg_flow_num:,}"
            st.metric("平均客流", avg_flow_str, "人次")

        # 省份统计表格
        st.divider()
        st.subheader("📊 各省份景区统计详情")
        province_stats = filter_df.groupby("省/市/区").agg(
            景区数量=("名称", "count"),
            总客流=("销量", "sum"),
            平均评分=("评分", "mean")
        ).reset_index()
        province_stats["总客流"] = province_stats["总客流"].apply(lambda x: f"{int(x):,}")
        province_stats["平均评分"] = province_stats["平均评分"].round(2)
        st.dataframe(province_stats, use_container_width=True)

# ===================== 页面5：免费/收费景区对比 =====================
elif page == "免费/收费景区对比":
    st.title("🎫 免费与收费景区对比分析")
    st.divider()
    st.subheader("1. 两类景区评分分布对比")
    fig_compare = px.histogram(
        filter_df,
        x="评分",
        color="是否免费",
        title="免费景区 VS 收费景区 评分分布",
        barmode="group"
    )
    st.plotly_chart(fig_compare, use_container_width=True)

    st.subheader("2. 两类景区平均客流对比")
    group_df = filter_df.groupby("是否免费")["销量"].mean().reset_index()
    fig_group = px.bar(group_df, x="是否免费", y="销量", title="免费/收费景区平均客流", labels={"销量": "平均客流人次"})
    st.plotly_chart(fig_group, use_container_width=True)

    st.subheader("3. 两类景区数量对比")
    count_df = filter_df.groupby("是否免费").size().reset_index(name="数量")
    fig_count = px.pie(count_df, names="是否免费", values="数量", title="免费/收费景区数量占比")
    st.plotly_chart(fig_count, use_container_width=True)

    st.subheader("4. 各星级免费/收费分布")
    star_free_df = filter_df.groupby(["星级", "是否免费"]).size().reset_index(name="数量")
    fig_star_free = px.bar(
        star_free_df,
        x="星级",
        y="数量",
        color="是否免费",
        title="各星级景区免费/收费分布",
        barmode="group"
    )
    st.plotly_chart(fig_star_free)