stimport streamlit as st
import pandas as pd
import sqlite3
from pathlib import Path
import datetime
from sqlite3 import Error

# 设置页面配置
st.set_page_config(page_title="个人信息管理系统", page_icon="🌱", layout="wide")

# 配置数据存储路径
BASE_DIR = Path().parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "personal_records.db"
DATA_DIR.mkdir(parents=True, exist_ok=True)


# 数据库连接函数
def create_connection():
    """创建数据库连接"""
    conn = None
    try:
        conn = sqlite3.connect(DB_PATH)
        return conn
    except Error as e:
        st.error(f"数据库连接错误: {e}")
    return conn


# 初始化数据库表
def init_db():
    """初始化数据库表结构"""
    conn = create_connection()
    if conn is not None:
        try:
            c = conn.cursor()
            # 创建records表
            c.execute('''
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT,
                priority TEXT,
                due_date DATE,
                completed BOOLEAN DEFAULT 0,
                notes TEXT,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
            ''')
            conn.commit()
        except Error as e:
            st.error(f"初始化数据库错误: {e}")
        finally:
            conn.close()


# 加载数据
def load_data() -> pd.DataFrame:
    """从数据库加载所有记录"""
    conn = create_connection()
    if conn is not None:
        try:
            query = "SELECT * FROM records ORDER BY created_at DESC"
            df = pd.read_sql_query(query, conn)
            # 转换数据类型
            if not df.empty:
                df['due_date'] = pd.to_datetime(df['due_date'], errors='coerce')
                df['completed'] = df['completed'].astype(bool)
                df['created_at'] = pd.to_datetime(df['created_at'])
            return df
        except Error as e:
            st.error(f"加载数据错误: {e}")
            return pd.DataFrame()
        finally:
            conn.close()
    return pd.DataFrame()


# 添加新记录
def add_record(title, category, priority, due_date, completed, notes):
    """添加新记录到数据库"""
    conn = create_connection()
    if conn is not None:
        try:
            c = conn.cursor()
            query = '''
            INSERT INTO records (title, category, priority, due_date, completed, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            '''
            created_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            c.execute(query, (title, category, priority, due_date, completed, notes, created_at))
            conn.commit()
            return c.lastrowid  # 返回新插入记录的ID
        except Error as e:
            st.error(f"添加记录错误: {e}")
            return None
        finally:
            conn.close()
    return None


# 更新记录
def update_record(record_id, title, category, priority, due_date, completed, notes):
    """更新数据库中的记录"""
    conn = create_connection()
    if conn is not None:
        try:
            c = conn.cursor()
            query = '''
            UPDATE records 
            SET title = ?, category = ?, priority = ?, due_date = ?, completed = ?, notes = ?
            WHERE id = ?
            '''
            c.execute(query, (title, category, priority, due_date, completed, notes, record_id))
            conn.commit()
            return c.rowcount > 0  # 返回是否有记录被更新
        except Error as e:
            st.error(f"更新记录错误: {e}")
            return False
        finally:
            conn.close()
    return False


# 删除记录
def delete_record(record_id):
    """从数据库删除记录"""
    conn = create_connection()
    if conn is not None:
        try:
            c = conn.cursor()
            query = "DELETE FROM records WHERE id = ?"
            c.execute(query, (record_id,))
            conn.commit()
            return c.rowcount > 0  # 返回是否有记录被删除
        except Error as e:
            st.error(f"删除记录错误: {e}")
            return False
        finally:
            conn.close()
    return False


# 输入表单 - 添加新记录
def add_form():
    with st.form("add_form", clear_on_submit=True):
        st.subheader("添加新记录")

        # 标题（文本输入）
        title = st.text_input("标题 *", placeholder="例如：完成课程论文")

        # 类别（下拉选择）
        CATEGORIES = ["学习", "工作", "生活", "健康", "财务", "其他"]
        category = st.selectbox("类别", CATEGORIES, index=0)

        # 重要程度（单选按钮）
        priority = st.radio(
            "重要程度",
            ["低", "中", "高"],
            horizontal=True
        )

        # 截止日期（日期选择器）
        due_date = st.date_input(
            "截止日期",
            datetime.date.today() + datetime.timedelta(days=7),
            help="选择任务的截止日期"
        )

        # 完成状态（复选框）
        completed = st.checkbox("是否已完成", value=False)

        # 备注（文本区域）
        notes = st.text_area(
            "备注（可选）",
            placeholder="添加详细描述、关键信息或行动项...",
            height=100
        )

        # 提交按钮
        submitted = st.form_submit_button(
            "保存记录",
            type="primary",
            use_container_width=True
        )

    if submitted:
        if not title.strip():
            st.error("标题为必填项，请填写！")
            return False

        # 转换日期格式
        due_date_str = due_date.strftime("%Y-%m-%d") if due_date else None

        # 保存记录
        record_id = add_record(title, category, priority, due_date_str, completed, notes)
        if record_id:
            st.success(f"记录已成功保存 ✅ (ID: {record_id})")
            return True
    return False


# 更新表单
def update_form(record):
    with st.form(f"update_form_{record['id']}", clear_on_submit=True):
        st.subheader(f"编辑记录 #{record['id']}")

        # 标题（文本输入）
        title = st.text_input("标题 *", value=record['title'], placeholder="例如：完成课程论文")

        # 类别（下拉选择）
        CATEGORIES = ["学习", "工作", "生活", "健康", "财务", "其他"]
        category_idx = CATEGORIES.index(record['category']) if record['category'] in CATEGORIES else 0
        category = st.selectbox("类别", CATEGORIES, index=category_idx)

        # 重要程度（单选按钮）
        priorities = ["低", "中", "高"]
        priority_idx = priorities.index(record['priority']) if record['priority'] in priorities else 1
        priority = st.radio(
            "重要程度",
            priorities,
            index=priority_idx,
            horizontal=True
        )

        # 截止日期（日期选择器）
        due_date = record['due_date']
        if pd.notna(due_date) and isinstance(due_date, str):
            try:
                due_date = datetime.datetime.strptime(due_date, "%Y-%m-%d").date()
            except:
                due_date = datetime.date.today() + datetime.timedelta(days=7)
        elif not pd.notna(due_date):
            due_date = datetime.date.today() + datetime.timedelta(days=7)

        due_date = st.date_input(
            "截止日期",
            due_date,
            help="选择任务的截止日期"
        )

        # 完成状态（复选框）
        completed = st.checkbox("是否已完成", value=record['completed'])

        # 备注（文本区域）
        notes = st.text_area(
            "备注（可选）",
            value=record['notes'] if pd.notna(record['notes']) else "",
            height=100
        )

        # 提交按钮
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(
                "更新记录",
                type="primary",
                use_container_width=True
            )
        with col2:
            cancelled = st.form_submit_button(
                "取消",
                type="secondary",
                use_container_width=True
            )

    if cancelled:
        return "cancelled"

    if submitted:
        if not title.strip():
            st.error("标题为必填项，请填写！")
            return False

        # 转换日期格式
        due_date_str = due_date.strftime("%Y-%m-%d") if due_date else None

        # 更新记录
        success = update_record(record['id'], title, category, priority, due_date_str, completed, notes)
        if success:
            st.success(f"记录已成功更新 ✅")
            return True
    return False


# 主函数
def main():
    # 初始化数据库
    init_db()

    # 加载数据
    df = load_data()

    # 页面标题
    st.title("🌱 个人信息管理系统")
    st.caption("高效管理您的学习、工作和生活记录，让一切井井有条")
    st.divider()

    # 侧边栏导航
    menu = ["添加记录", "查看/管理记录"]
    choice = st.sidebar.selectbox("功能菜单", menu)

    if choice == "添加记录":
        # 添加新记录表单
        st.subheader("📝 添加新记录")
        if add_form():
            # 刷新数据（修复：使用正式版rerun）
            st.rerun()
        st.divider()
        st.info("提示：添加记录后，可以在『查看/管理记录』页面进行编辑和删除操作。")

    elif choice == "查看/管理记录":
        st.subheader("📊 记录列表与管理")

        # 过滤控件
        col1, col2, col3 = st.columns(3)
        with col1:
            categories = ["全部"] + sorted(df["category"].unique().tolist()) if not df.empty else ["全部"]
            filter_category = st.selectbox("按类别过滤", categories, index=0)
        with col2:
            priorities = ["全部"] + sorted(df["priority"].unique().tolist()) if not df.empty else ["全部"]
            filter_priority = st.selectbox("按重要程度过滤", priorities, index=0)
        with col3:
            filter_completed = st.selectbox("按完成状态过滤", ["全部", "已完成", "未完成"], index=0)

        # 应用过滤
        filtered_df = df.copy()
        if filter_category != "全部" and not filtered_df.empty:
            filtered_df = filtered_df[filtered_df["category"] == filter_category]
        if filter_priority != "全部" and not filtered_df.empty:
            filtered_df = filtered_df[filtered_df["priority"] == filter_priority]
        if filter_completed != "全部" and not filtered_df.empty:
            completed_status = (filter_completed == "已完成")
            filtered_df = filtered_df[filtered_df["completed"] == completed_status]

        # 显示记录
        if not filtered_df.empty:
            # 排序
            display_df = filtered_df.sort_values(by=["due_date", "priority"], ascending=[True, False])

            # 显示数据表格
            st.dataframe(
                display_df,
                column_config={
                    "id": "编号",
                    "title": "标题",
                    "category": "类别",
                    "priority": "重要程度",
                    "due_date": st.column_config.DateColumn("截止日期"),
                    "completed": st.column_config.CheckboxColumn("已完成"),
                    "notes": "备注",
                    "created_at": st.column_config.DatetimeColumn("创建时间")
                },
                hide_index=True,
                use_container_width=True
            )

            # 数据导出
            csv_data = display_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="下载当前数据",
                data=csv_data,
                file_name=f"personal_records_{datetime.date.today()}.csv",
                mime="text/csv",
                use_container_width=True
            )

            st.subheader("🔧 记录管理")
            # 选择要操作的记录
            record_ids = ["请选择记录"] + sorted(filtered_df["id"].tolist(), reverse=True)
            selected_id = st.selectbox("选择要操作的记录ID", record_ids, index=0)

            if selected_id != "请选择记录":
                # 获取选中的记录
                record = filtered_df[filtered_df["id"] == selected_id].iloc[0].to_dict()

                # 操作选项
                action = st.radio("选择操作", ["查看详情", "编辑记录", "删除记录"], horizontal=True)

                if action == "查看详情":
                    st.write("### 记录详情")
                    st.write(f"**ID:** {record['id']}")
                    st.write(f"**标题:** {record['title']}")
                    st.write(f"**类别:** {record['category']}")
                    st.write(f"**重要程度:** {record['priority']}")
                    st.write(f"**截止日期:** {record['due_date']}")
                    st.write(f"**完成状态:** {'已完成' if record['completed'] else '未完成'}")
                    st.write(f"**备注:** {record['notes'] if pd.notna(record['notes']) else '无'}")
                    st.write(f"**创建时间:** {record['created_at']}")

                elif action == "编辑记录":
                    result = update_form(record)
                    if result == "cancelled":
                        # 修复：使用正式版rerun
                        st.rerun()
                    if result:
                        # 刷新数据（修复：使用正式版rerun）
                        st.rerun()

                elif action == "删除记录":
                    st.warning(f"您确定要删除 ID 为 {selected_id} 的记录吗？此操作不可恢复。")
                    col1, col2 = st.columns(2)
                    with col1:
                        if st.button("确认删除", type="primary", use_container_width=True):
                            if delete_record(selected_id):
                                st.success(f"ID 为 {selected_id} 的记录已成功删除。")
                                # 刷新数据（修复：使用正式版rerun）
                                st.rerun()
                    with col2:
                        if st.button("取消删除", type="secondary", use_container_width=True):
                            st.info("删除操作已取消。")
        else:
            st.info("没有符合条件的记录，请先添加新记录。")


if __name__ == "__main__":
    main()