import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter

DEFAULT_FONT_NAME = 'Times New Roman'
DEFAULT_FONT_SIZE = 12

def parse_fy_excel(file_path):
    df = pd.read_excel(file_path, header=None)
    
    header_row_idx = -1
    for idx, row in df.iterrows():
        row_str = " ".join([str(cell).lower() for cell in row.values if pd.notna(cell)])
        if "name of student" in row_str:
            header_row_idx = int(str(idx))
            break
            
    if header_row_idx <= 0:
        return [], {}
        
    main_header = df.iloc[header_row_idx - 1]
    sub_header = df.iloc[header_row_idx]
    
    subject_names = {}
    col_mapping = {}
    current_subject_code = None
    
    for col_idx in range(len(main_header)):
        cell_val = str(main_header[col_idx]).strip() if pd.notna(main_header[col_idx]) else ""
        sub_val = str(sub_header[col_idx]).strip() if pd.notna(sub_header[col_idx]) else ""
        
        if cell_val and cell_val.lower() != 'nan' and (":" in cell_val or "-" in cell_val) and "Total" not in cell_val and "SGPA" not in cell_val:
            delim = ":" if ":" in cell_val else "-"
            parts = cell_val.split(delim, 1)
            code = parts[0].strip()
            name = parts[1].strip() if len(parts) > 1 else ""
            current_subject_code = code
            subject_names[code] = name
            
        combined_val = (cell_val.upper() if cell_val.lower() != 'nan' else "") + " " + (sub_val.upper() if sub_val.lower() != 'nan' else "")
        
        if "PRN" in combined_val:
             col_mapping[col_idx] = "PRN"
        elif "ERN" in combined_val:
             col_mapping[col_idx] = "ERN"
        elif "NAME OF STUDENT" in combined_val:
             col_mapping[col_idx] = "Student Name"
        elif "TOTAL GRADE POINTS" in combined_val or "TOTAL GRADE" in combined_val:
             col_mapping[col_idx] = "Total Grade Points"
        elif "TOTAL CREDITS" in combined_val:
             col_mapping[col_idx] = "Total Credits Earned"
        elif "SGPA" in combined_val:
             col_mapping[col_idx] = "SGPA"
        
        if current_subject_code:
            if "Grade Point" in sub_val and "Earned" not in sub_val:
                col_mapping[col_idx] = f"{current_subject_code} Grade Point"
            elif "Credit" in sub_val:
                col_mapping[col_idx] = f"{current_subject_code} Credit"
            elif "Earned" in sub_val or "Grade Points Earned" in sub_val:
                col_mapping[col_idx] = f"{current_subject_code} Grade Points Earned"
            elif "Grade" in sub_val and "Point" not in sub_val and "Earned" not in sub_val:
                col_mapping[col_idx] = f"{current_subject_code} Grade"
                
    students_data = []
    start_row = header_row_idx + 1
    for idx in range(start_row, len(df)):
        row = df.iloc[idx]
        student = {}
        has_data = False
        
        for col_idx, field_name in col_mapping.items():
            val = row[col_idx]
            val = val if pd.notna(val) else ""
            student[field_name] = str(val).strip()
            if field_name == "Student Name" and val and str(val).strip().lower() != "nan":
                has_data = True
                
        if has_data:
            result = "PASS"
            sgpa = student.get("SGPA", "")
            if sgpa == "#N/A" or not sgpa or "FAIL" in sgpa.upper() or "F" in sgpa.upper() or sgpa.lower() == "nan":
                result = "FAIL"
            else:
                for key, val in student.items():
                    if "Grade" in key and "Point" not in key and val == "F":
                        result = "FAIL"
                        break
                        
            student["Result"] = result
            students_data.append(student)
            
    return students_data, subject_names

def add_institute_header(ws, title, year, df, end_column, semester='I', department='COMPUTER SCIENCE & ENGINEERING', academic_year='2025-26', show_overall=False):
    sem = semester.upper().strip()
    is_even = sem in ['II', 'IV', 'VI', 'VIII', '2', '4', '6', '8']
    term = "Summer" if is_even else "Winter"
    exam_month = "MAY/JUNE" if is_even else "NOV/DEC"
    
    header_lines = [
        "MSPM'S",
        "DEOGIRI INSTITUTE OF ENGINEERING AND MANAGEMENT STUDIES, CHHATRAPATI SAMBHAJINAGAR",
        f"DEPARTMENT OF {department.upper()}",
        f"Dr.B.A.T.U. Engineering Examination {exam_month} {academic_year} SEMESTER {sem} {term} {academic_year[-2:]}",
        f"{year.upper()} YEAR {title.upper()}",
        ""
    ]
    
    if show_overall:
        total_students = len(df)
        total_pass = len(df[df['Result'] == 'PASS']) if 'Result' in df.columns else 0
        overall_result = round((total_pass / total_students) * 100, 2) if total_students > 0 else 0
        header_lines.append(f"Overall Result: {overall_result}%")
        header_lines.append("")
        
    for r_idx, line in enumerate(header_lines, 1):
        ws.append([line])
        if end_column > 1:
            ws.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=end_column)
        cell = ws.cell(row=r_idx, column=1)
        if line:
            cell.font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)
        else:
            cell.font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE)
        if show_overall and r_idx == 7:
            cell.alignment = Alignment(horizontal='left', vertical='center', wrap_text=True)
        else:
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)

def add_institute_footer(ws, end_column):
    footer_row = ws.max_row + 8
    pos_hod = 2 if end_column >= 3 else 1
    pos_dir = end_column - 1 if end_column >= 3 else end_column
    
    ws.cell(row=footer_row, column=pos_hod, value="HOD").font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)
    if end_column >= 2:
        ws.cell(row=footer_row, column=pos_dir, value="Director").font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)

def generate_fy_excel_report(data, output_path, year='first', semester='I', department='COMPUTER SCIENCE & ENGINEERING', academic_year='2025-26', subject_names=None):
    if subject_names is None:
        subject_names = {}
    if not data:
        return
        
    df = pd.DataFrame(data)
    
    subject_codes = set()
    for col in df.columns:
        if " Grade" in col and "Point" not in col and col != "Total Grade":
            subject_codes.add(col.split(" Grade")[0])
    subject_codes = sorted(list(subject_codes))
    
    cols = ['ERN', 'PRN', 'Student Name']
    for code in subject_codes:
        cols.extend([f"{code} Grade", f"{code} Grade Point", f"{code} Credit", f"{code} Grade Points Earned"])
    cols.extend(['Total Grade Points', 'Total Credits Earned', 'SGPA', 'Result'])
    
    for col in cols:
        if col not in df.columns:
            df[col] = ""
            
    df = df[cols]
    wb = Workbook()
    
    ws_result = wb.active
    ws_result.title = "Subject Wise Report"
    
    header_font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True, color="FFFFFF")
    default_font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE)
    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
    align_center = Alignment(horizontal='center', vertical='center')
    fill_info = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    fill_result = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
    
    add_institute_header(ws_result, "RESULT ANALYSIS", year, df, len(cols), semester, department, academic_year)
    
    ws_result.append(cols)
    cols_row_idx = ws_result.max_row
    
    for cell in ws_result[cols_row_idx]:
        cell.font = header_font
        cell.alignment = align_center
        cell.border = border
        if cell.value in ['ERN', 'PRN', 'Student Name']:
            cell.fill = fill_info
        elif cell.value in ['Total Grade Points', 'Total Credits Earned', 'SGPA', 'Result']:
            cell.fill = fill_result
        else:
            subj = cell.value.split()[0] if cell.value else ""
            if subj in subject_codes:
                idx = subject_codes.index(subj)
                colors = ["4472C4", "ED7D31", "A5A5A5", "FFC000", "5B9BD5", "70AD47", "9E480E", "997300"]
                cell.fill = PatternFill(start_color=colors[idx % len(colors)], end_color=colors[idx % len(colors)], fill_type="solid")
                
    for row in dataframe_to_rows(df, index=False, header=False):
        ws_result.append(row)
        
    for row in ws_result.iter_rows(min_row=cols_row_idx + 1, max_col=ws_result.max_column, max_row=ws_result.max_row):
        for cell in row:
            if cell.column == 2:
                cell.alignment = Alignment(horizontal='left', vertical='center')
            else:
                cell.alignment = align_center
            cell.border = border
            cell.font = default_font
            
    add_institute_footer(ws_result, len(cols))
    
    # 2. Topper List
    ws_toppers = wb.create_sheet("Topper list")
    df_passed = df[df['Result'] == 'PASS'].copy()
    if not df_passed.empty and 'SGPA' in df_passed.columns:
        df_passed['SGPA'] = pd.to_numeric(df_passed['SGPA'], errors='coerce')
        df_toppers = pd.DataFrame(df_passed).sort_values(by='SGPA', ascending=False).head(10)
        
        add_institute_header(ws_toppers, "RESULT ANALYSIS\nList of Toppers", year, df, 5, semester, department, academic_year)
        
        ws_toppers.append(['Rank', 'ERN', 'PRN', 'Student Name', 'SGPA', 'Total Grade Points'])
        header_row_idx = ws_toppers.max_row
        for cell in ws_toppers[header_row_idx]:
            cell.font = header_font
            cell.alignment = align_center
            cell.border = border
            cell.fill = fill_info
            
        for idx, row in enumerate(dataframe_to_rows(df_toppers[['ERN', 'PRN', 'Student Name', 'SGPA', 'Total Grade Points']], index=False, header=False), 1):
            ws_toppers.append([idx] + row)
            
        for row in ws_toppers.iter_rows(min_row=header_row_idx + 1, max_row=ws_toppers.max_row):
             for cell in row:
                  cell.border = border
                  if cell.column in [2, 3]:
                      cell.alignment = Alignment(horizontal='left', vertical='center')
                  else:
                      cell.alignment = align_center
                  cell.font = default_font
                  
        add_institute_footer(ws_toppers, 5)

    # 3. Pass Fail Status
    ws_stats = wb.create_sheet("Pass Fail Status")
    add_institute_header(ws_stats, "PASS FAIL STATUS", year, df, 6, semester, department, academic_year)
    
    status_counts = df['Result'].value_counts().to_dict()
    
    ws_stats.append(['Status', 'Count', '', '', '', ''])
    header_row_idx = ws_stats.max_row
    ws_stats.merge_cells(start_row=header_row_idx, start_column=2, end_row=header_row_idx, end_column=6)
    
    for cell in ws_stats[header_row_idx]:
        cell.font = header_font
        cell.alignment = align_center
        cell.border = border
        cell.fill = fill_info
        
    for status_val, count in status_counts.items():
        ws_stats.append([status_val, count, '', '', '', ''])
        r_idx = ws_stats.max_row
        ws_stats.merge_cells(start_row=r_idx, start_column=2, end_row=r_idx, end_column=6)
        
    ws_stats.append(['Total Students', len(df), '', '', '', ''])
    r_idx = ws_stats.max_row
    ws_stats.merge_cells(start_row=r_idx, start_column=2, end_row=r_idx, end_column=6)
    
    for row in ws_stats.iter_rows(min_row=header_row_idx + 1, max_row=ws_stats.max_row):
        for cell in row:
             cell.border = border
             cell.alignment = align_center
             if row[0].row == ws_stats.max_row:
                 cell.font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)
             else:
                 cell.font = default_font
    
    add_institute_footer(ws_stats, 6)
    
    # 4. Subject Analysis
    ws_sub = wb.create_sheet("subject wise")
    
    headers = [
        "Subject Code", 
        "Subject Name",
        "Total Appeared"
    ]
    grade_list = ['A+', 'A', 'B+', 'B', 'C', 'D', 'F', 'AB', 'ML']
    headers.extend(grade_list)
    headers.extend(["PASS", "%"])
    
    add_institute_header(ws_sub, "SUBJECTWISE RESULT ANALYSIS", year, df, len(headers), semester, department, academic_year, show_overall=True)
    
    ws_sub.append(headers)
    header_row_idx = ws_sub.max_row
    
    for cell in ws_sub[header_row_idx]:
        cell.font = header_font
        cell.alignment = align_center
        cell.border = border
        cell.fill = fill_info
    
    for code in subject_codes:
        grade_col = f"{code} Grade"
        if grade_col in df.columns:
            grades = df[grade_col].dropna().astype(str).str.strip().str.upper()
            
            appeared = len(grades[grades != ''])
            if appeared == 0:
                continue
                
            counts = {g: 0 for g in grade_list}
            for g in grades:
                # Direct match for the grades
                if g in counts:
                    counts[g] += 1
                    
            passed = sum(counts[g] for g in ['A+', 'A', 'B+', 'B', 'C', 'D'])
            pass_pct = round((passed / appeared * 100), 2) if appeared > 0 else 0
            
            subj_name = subject_names.get(code, "")
            
            row_data = [
                code,
                subj_name,
                appeared
            ]
            row_data.extend([counts[g] for g in grade_list])
            row_data.extend([passed, f"{pass_pct}%"])
            
            ws_sub.append(row_data)

    for row in ws_sub.iter_rows(min_row=header_row_idx + 1, max_row=ws_sub.max_row):
        for cell in row:
             cell.border = border
             cell.alignment = align_center
             cell.font = default_font
             
    add_institute_footer(ws_sub, len(headers))
    
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        for col_idx, col in enumerate(sheet.columns, 1):
            max_length = 0
            col_letter = get_column_letter(col_idx)
            for cell in col:
                if cell.value is not None:
                    try:
                        cell_text = str(cell.value)
                        if len(cell_text) > max_length and len(cell_text) < 50:
                            max_length = len(cell_text)
                    except Exception:
                        pass
            adjusted_width = min(max(max_length + 4, 16), 40)
            sheet.column_dimensions[col_letter].width = adjusted_width

    wb.save(output_path)
    return output_path
