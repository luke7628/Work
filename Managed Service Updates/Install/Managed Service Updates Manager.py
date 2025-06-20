import os
import pandas as pd
from datetime import datetime, timedelta
from openpyxl import Workbook
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import Alignment, PatternFill, Border, Side, Font
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
import re

def get_base_dir():
    """获取脚本所在目录"""
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

def get_paths():
    """获取原始数据目录、输出目录和标题文件路径"""
    base_dir = get_base_dir()
    raw_dir = os.path.join(base_dir, "Raw")
    output_dir = base_dir
    titles_path = os.path.join(raw_dir, "raw titles.txt")
    return raw_dir, output_dir, titles_path

def load_titles(titles_path):
    """加载标题文件，一行一个字段名"""
    with open(titles_path, encoding="utf-8") as f:
        titles = [line.strip() for line in f if line.strip()]
    return titles

def format_dataframe(df, titles):
    """格式化数据框，保留指定标题列并处理特定列格式"""
    df.columns = [str(col).strip() for col in df.columns]
    df_out = df[[title for title in titles if title in df.columns]]

    # 格式化硬件序列号列
    if "Hardware Serial Number" in df_out.columns:
        df_out["Hardware Serial Number"] = df_out["Hardware Serial Number"].apply(
            lambda x: str(x).strip() if pd.notnull(x) else ""
        )

    # 格式化时间列
    if "Agent Disconnect Time" in df_out.columns:
        df_out["Agent Disconnect Time"] = df_out["Agent Disconnect Time"].apply(
            lambda x: parse_date_safe(x) if pd.notnull(x) else x
        )
    return df_out

def parse_date_safe(date_str):
    """尝试提取日期部分并转换为澳大利亚格式 (DD/MM/YYYY)，并为个位数的日和月添加前导零"""
    # 定义支持的日期格式
    formats = ["%d/%m/%Y", "%m/%d/%Y", "%Y/%m/%d", "%d-%m-%Y", "%m-%d-%Y"]
    
    # 尝试解析日期
    for fmt in formats:
        try:
            parsed_date = datetime.strptime(date_str, fmt)
            # 转换为澳大利亚格式并返回
            return parsed_date.strftime("%d/%m/%Y")
        except ValueError:
            continue  # 如果解析失败，尝试下一个格式
    
    # 如果正则表达式可以提取日期部分
    match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", date_str)
    if match:
        day, month, year = match.groups()
        day = day.zfill(2)
        month = month.zfill(2)
        return f"{day}/{month}/{year}"
    
    # 如果无法解析，返回原始值
    return date_str

def create_asset_summary(ws1, wb):
    """创建新的页面并实现统计功能"""
    ws2 = wb.create_sheet(title="Asset Summary & Analytics")

    # 动态获取列索引
    headers = [str(cell.value).strip() for cell in ws1[1]]  # 获取标题行并去除多余空格
    print("标题行内容：", headers)  # 调试信息
    try:
        path_index = headers.index("Path") + 1  # Path列索引
        model_index = headers.index("Model") + 1  # Model列索引
        oem_version_index = headers.index("OEM Version") + 1  # OEM Version列索引
        agent_disconnect_index = headers.index("Agent Disconnect Time") + 1  # Agent Disconnect Time列索引
    except ValueError as e:
        print(f"错误：无法找到指定列 - {e}")
        return

    # 获取数据列
    path_column = [cell[0] for cell in ws1.iter_rows(min_col=path_index, max_col=path_index, min_row=2, values_only=True)]
    model_column = [cell[0] for cell in ws1.iter_rows(min_col=model_index, max_col=model_index, min_row=2, values_only=True)]
    oem_version_column = [cell[0] for cell in ws1.iter_rows(min_col=oem_version_index, max_col=oem_version_index, min_row=2, values_only=True)]
    agent_disconnect_column = [cell[0] for cell in ws1.iter_rows(min_col=agent_disconnect_index, max_col=agent_disconnect_index, min_row=2, values_only=True)]

    # 第一个表格：统计Site和Number of devices
    unique_sites = list(set(path_column))
    unique_sites.sort()  # 排序以便输出一致
    ws2.append(["Site", "Number of devices"])
    for site in unique_sites:
        count = path_column.count(site)
        ws2.append([site, count])

    # 添加Total行
    total_row = ws2.max_row + 1
    ws2.append(["Total", f"=SUM(B2:B{total_row - 1})"])

    # 定义第一个表格区域
    table1 = Table(
        displayName="SiteSummary",
        ref=f"A1:B{ws2.max_row}"  # 确保范围正确
    )
    style1 = TableStyleInfo(
        name="TableStyleMedium2",  # 使用 TableStyleMedium2 样式
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )
    table1.tableStyleInfo = style1
    ws2.add_table(table1)

    # 自动调整第一个表格的列宽
    for col in ws2.iter_cols(min_col=1, max_col=2, max_row=ws2.max_row):
        max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
        col_letter = col[0].column_letter
        ws2.column_dimensions[col_letter].width = max_length + 2

    # 在两个表格之间插入一个空白行
    ws2.append([])

    # 第二个表格：统计Model和OEM Version
    unique_oem_versions = list(set(oem_version_column))
    unique_oem_versions = [str(version) for version in unique_oem_versions if str(version).strip()]  # 过滤空白值
    if unique_oem_versions:  # 检查是否有非空值
        ws2.append(["Model", "Current OEM Version", "Recommended OEM Version"])
        unique_oem_versions.sort()  # 排序以便输出一致

        # 创建一个临时列表用于排序
        sorted_data = []
        for oem_version in unique_oem_versions:
            # 找到对应的Model
            model = next((model_column[i] for i, v in enumerate(oem_version_column) if str(v) == oem_version), "")
            sorted_data.append([model, oem_version, ""])  # 推荐版本可以根据逻辑填充

        # 按 Model 列排序
        sorted_data.sort(key=lambda x: str(x[0]))  # 按 Model 列排序 A to Z

        # 将排序后的数据写入表格
        for row in sorted_data:
            ws2.append(row)

        # 定义第二个表格区域
        start_row = ws2.max_row - len(sorted_data)
        table2 = Table(
            displayName="OEMVersionSummary",
            ref=f"A{start_row}:C{ws2.max_row}"  # 确保范围正确
        )
        style2 = TableStyleInfo(
            name="TableStyleMedium9",  # 使用 TableStyleMedium9 样式
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )
        table2.tableStyleInfo = style2
        ws2.add_table(table2)

        # 自动调整第二个表格的列宽
        for col in ws2.iter_cols(min_col=1, max_col=3, min_row=start_row, max_row=ws2.max_row):
            max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            col_letter = col[0].column_letter
            ws2.column_dimensions[col_letter].width = max_length + 2

    # 在第三个表格和第四个表格之间插入一个空白行
    ws2.append([])

    # 第四个表格：统计Agent Disconnect Time
    ws2.append(["Agent Disconnect Time", "Number of devices"])  # 正确设置标题
    today = datetime.now()
    one_week_count = sum(1 for time in agent_disconnect_column if is_within_days(time, today, 7))
    one_month_count = sum(1 for time in agent_disconnect_column if is_within_days(time, today, 30))
    three_months_count = sum(1 for time in agent_disconnect_column if is_within_days(time, today, 90))
    ws2.append(["Within a Week", one_week_count])
    ws2.append(["Within a Month", one_month_count])
    ws2.append(["Within 3 Months", three_months_count])

    # 定义第四个表格区域
    table4 = Table(
        displayName="AgentDisconnectSummary",
        ref=f"A{ws2.max_row - 3}:B{ws2.max_row}"  # 确保范围正确
    )
    style4 = TableStyleInfo(
        name="TableStyleMedium9",  # 使用 TableStyleMedium9 样式
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False
    )
    table4.tableStyleInfo = style4
    ws2.add_table(table4)

    # 自动调整第四个表格的列宽
    for col in ws2.iter_cols(min_col=1, max_col=2, min_row=ws2.max_row - 3, max_row=ws2.max_row):
        max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
        col_letter = col[0].column_letter
        ws2.column_dimensions[col_letter].width = max_length + 2


def is_within_days(date_str, today, days):
    """检查日期是否在指定天数内"""
    try:
        date = datetime.strptime(date_str, "%d/%m/%Y")
        return (today - date).days <= days
    except ValueError:
        return False

def save_to_excel(df_out, raw_csv_path, output_dir):
    """将格式化后的数据保存到Excel文件，并定义表格区域"""
    base_name = os.path.splitext(os.path.basename(raw_csv_path))[0]
    timestamp = datetime.now().strftime("%y%m%d_%H%M")
    out_name = f"{base_name}_{timestamp}.xlsx"
    out_path = os.path.join(output_dir, out_name)

    wb = Workbook()

    # 第一页：格式化原始内容
    ws1 = wb.active
    ws1.title = "Formatted Data"

    # 将数据框内容写入工作表
    for row in dataframe_to_rows(df_out, index=False, header=True):
        ws1.append(row)

    # 设置单元格格式为 Custom\0
    for row in ws1.iter_rows(min_row=2, max_row=ws1.max_row, min_col=1, max_col=ws1.max_column):
        for cell in row:
            if cell.column_letter == 'H':  # 假设 Hardware Serial Number 在第 H 列
                cell.number_format = '0'  # 设置单元格格式为 Custom\0

    # 自动调整列宽
    for col in ws1.columns:
        max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
        col_letter = col[0].column_letter
        ws1.column_dimensions[col_letter].width = max_length + 2

    # 定义表格区域
    if ws1.max_row > 1:
        table = Table(
            displayName="DataTable",
            ref=f"A1:{get_column_letter(ws1.max_column)}{ws1.max_row}"
        )
        style = TableStyleInfo(
            name="TableStyleMedium2",  # 使用 TableStyleMedium2 样式
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False
        )
        table.tableStyleInfo = style
        ws1.add_table(table)

    # 创建新的页面并实现统计功能
    create_asset_summary(ws1, wb)

    # 保存文件
    wb.save(out_path)
    wb.close()
    print(f"保存文件：{out_path}")

def preprocess_agent_disconnect_time(df):
    """预处理 Agent Disconnect Time 列，确保日期格式统一为 DD/MM/YYYY"""
    if "Agent Disconnect Time" in df.columns:
        def clean_date(date_str):
            """清理日期字符串并转换为 DD/MM/YYYY 格式"""
            match = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", date_str)
            if match:
                day, month, year = match.groups()
                day = day.zfill(2)  # 添加前导零
                month = month.zfill(2)  # 添加前导零
                return f"{day}/{month}/{year}"
            return date_str  # 如果无法提取，保留原始值

        # 应用清理函数到 Agent Disconnect Time 列
        df["Agent Disconnect Time"] = df["Agent Disconnect Time"].apply(
            lambda x: clean_date(x) if pd.notnull(x) else x
        )
    return df

def process_csv(raw_csv_path, titles, output_dir):
    """处理单个CSV文件"""
    print(f"处理文件：{raw_csv_path}")
    # 读取数据并确保 Hardware Serial Number 列被正确处理
    df = pd.read_csv(raw_csv_path, encoding="utf-8", dtype=str)
    
    # 打印原始数据的列名
    print("原始数据列名：", df.columns)
    
    # 检查并处理 Hardware Serial Number 列
    if "Hardware Serial Number" in df.columns:
        df["Hardware Serial Number"] = df["Hardware Serial Number"].apply(
            lambda x: x.strip() if pd.notnull(x) else ""
        )
    
    # 预处理 Agent Disconnect Time 列
    df = preprocess_agent_disconnect_time(df)
    
    print("Agent Disconnect Time 列：", df["Agent Disconnect Time"].head())
    
    # 格式化数据框
    df_out = format_dataframe(df, titles)
    
    # 打印筛选后的数据框信息
    print("筛选后的数据框：", df_out.head())
    print("筛选后的数据框行数：", len(df_out))
    
    save_to_excel(df_out, raw_csv_path, output_dir)

def process_site_data(df):
    """使用 pandas 分组统计 Site 数据"""
    site_counts = df.groupby("Path").size().reset_index(name="Number of devices")
    return site_counts

def main():
    """主函数，处理所有CSV文件"""
    raw_dir, output_dir, titles_path = get_paths()
    titles = load_titles(titles_path)
    for filename in os.listdir(raw_dir):
        if filename.lower().endswith('.csv'):
            raw_csv_path = os.path.join(raw_dir, filename)
            process_csv(raw_csv_path, titles, output_dir)

if __name__ == "__main__":
    main()