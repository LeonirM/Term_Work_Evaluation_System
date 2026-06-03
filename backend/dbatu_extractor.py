import re
import pandas as pd
import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter

DEFAULT_FONT_NAME = 'Times New Roman'
DEFAULT_FONT_SIZE = 12

def get_closest_subject(x0, subjects):
    # Find the subject whose header x0 is closest to the given x0
    closest = None
    min_dist = float('inf')
    for subj in subjects:
        dist = abs(subj['x0'] - x0)
        if dist < min_dist:
            min_dist = dist
            closest = subj['code']
    return closest

def parse_dbatu_pdf(file_path, year='second'):
    all_students = []
    subject_names = {}
    
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            text = page.extract_text()
            if text:
                code_pattern = r'(?![0-9]+\s*:)(?![A-Z]+\s*:)[A-Z0-9\-]{5,16}'
                full_pattern = rf'({code_pattern})\s*:\s*(.*?)(?=\s*(?:{code_pattern}\s*:|Seat No\.|$))'
                matches = re.findall(full_pattern, text, re.DOTALL)
                for code, name in matches:
                    name = re.sub(r'\s*\(Credit\s*:\s*\d+\s*\)\s*', '', name).strip()
                    name = name.replace('\ufffd', '-').replace('\n', ' ')
                    subject_names[code.strip()] = name
                    
            words = page.extract_words()
            if not words:
                continue
                
            # Group words into lines based on `top` coordinate
            lines = []
            words.sort(key=lambda w: w['top'])
            current_line = []
            
            for w in words:
                if not current_line:
                    current_line.append(w)
                else:
                    if abs(w['top'] - current_line[0]['top']) <= 4:
                        current_line.append(w)
                    else:
                        lines.append(current_line)
                        current_line = [w]
            if current_line:
                lines.append(current_line)
                
            # Find subject headers
            subjects = []
            for line_idx, line in enumerate(lines):
                line.sort(key=lambda w: w['x0'])
                line_text = " ".join([w['text'] for w in line])
                if "Credit" not in line_text and "SEMESTER" not in line_text:
                    # Match words that are purely alphanumeric or contain hyphens, contain both letters and digits
                    # Second year codes might be longer (e.g. up to 16 chars) while Third year are typically shorter (up to 10 chars)
                    if year in ['third', 'fourth']:
                        subj_regex = r'^(?=.*[A-Z])(?=.*\d)[A-Z0-9\-]{5,10}$'
                    else:
                        subj_regex = r'^(?=.*[A-Z])(?=.*\d)[A-Z0-9\-]{5,16}$'
                        
                    subj_words = [w for w in line if re.match(subj_regex, w['text'])]
                    if len(subj_words) >= 4:
                        subjects = [{'code': w['text'], 'x0': w['x0'], 'x1': w['x1']} for w in subj_words]
                        
                        # Check for truncated suffixes in the format where codes sometimes wrap
                        # This prevents accidentally appending credit points (e.g. '3') in 3rd/4th year PDFs
                        if line_idx + 1 < len(lines):
                            next_line = lines[line_idx + 1]
                            for subj in subjects:
                                for nw in next_line:
                                    # If nw falls within the horizontal bounds of the subject code
                                    if (subj['x0'] - 15) <= nw['x0'] <= (subj['x1'] + 15) and re.match(r'^[A-Z0-9]{1,3}$', nw['text']):
                                        potential_code = subj['code'] + nw['text']
                                        # Validate against extracted subject names to prevent falsely appending credit numbers
                                        if potential_code in subject_names or any(k.startswith(potential_code) for k in subject_names.keys()):
                                            subj['code'] = potential_code
                                            break
                                        
                        break
            
            if not subjects:
                continue
            
            # Parse student blocks
            student_block = []
            in_block = False
            
            for line in lines:
                line.sort(key=lambda w: w['x0'])
                line_text = " ".join([w['text'] for w in line])
                
                # Detect PRN line (starts with 12+ digits)
                if re.match(r'^\d{12,16}', line[0]['text']):
                    if in_block:
                        # Process previous block
                        all_students.append(process_student_block(student_block, subjects))
                    in_block = True
                    student_block = [line]
                elif in_block:
                    student_block.append(line)
                    # Detect end of block (Grades line)
                    if any('/' in w['text'] for w in line) and any(re.match(r'^[A-Z]{2}$', w['text'].split('/')[1] if '/' in w['text'] else '') for w in line):
                        all_students.append(process_student_block(student_block, subjects))
                        in_block = False
                        student_block = []
            
            if in_block and student_block:
                all_students.append(process_student_block(student_block, subjects))

    return all_students, subject_names

def process_student_block(block, subjects):
    student = {}
    mark_lines = []
    
    prn_line = block[0]
    student['Enrollment No'] = prn_line[0]['text']
    
    # Extract name (words between PRN and college code)
    name_words = []
    for w in prn_line[1:]:
        if re.match(r'^\d{4,5}$', w['text']): # College code
            break
        name_words.append(w['text'])
    student['Student Name'] = " ".join(name_words).replace('(F)', '').strip()
    
    # Extract Status (PASS, FAIL, ATKT)
    for w in reversed(prn_line):
        if w['text'] in ['PASS', 'FAIL', 'ATKT', 'PROMOTED']:
            student['Result'] = w['text']
            break
    if 'Result' not in student:
        student['Result'] = 'UNKNOWN'
        
    grades_line = None
    
    for line in block[1:]:
        line_text = " ".join([w['text'] for w in line])
        
        # Check if it's grades line
        if any('/' in w['text'] for w in line) and any(re.match(r'^[A-Z]{2}$', w['text'].split('/')[1] if '/' in w['text'] else '') for w in line):
            grades_line = line
            break
            
        # Check for SGPA and Total Marks in rightmost words
        for w in reversed(line):
            if w['x0'] > 1200:
                if re.match(r'^\d+\.\d{2}$', w['text']):
                    val = float(w['text'])
                    if val <= 10.0 and 'SGPA' not in student:
                        student['SGPA'] = val
                elif re.match(r'^\d{3,4}$', w['text']) and 'Total Marks' not in student:
                    student['Total Marks'] = int(w['text'])
                    
        # Check if it's a mark line (contains digits, AB, FF, AU, |)
        mark_words = [w for w in line if re.match(r'^(\d{1,3}|AB|FF|EE|DD|ZOO|EX|AU|\|)$', w['text'])]
        if len(mark_words) >= 4:
            mark_lines.append(mark_words)

    # Initialize subject fields
    for subj in subjects:
        student[f"{subj['code']} ESE"] = ""
        student[f"{subj['code']} CA"] = ""
        student[f"{subj['code']} MID"] = ""
        student[f"{subj['code']} Total"] = ""
        student[f"{subj['code']} Grade"] = ""

    # Map marks based on number of lines
    if grades_line:
        for w in grades_line:
            if '/' in w['text'] or w['text'] == 'AU':
                subj_code = get_closest_subject(w['x0'], subjects)
                if subj_code:
                    if '/' in w['text']:
                        parts = w['text'].split('/')
                        if len(parts) >= 2:
                            student[f"{subj_code} Grade"] = parts[1]
                        else:
                            student[f"{subj_code} Grade"] = w['text']
                    else:
                        student[f"{subj_code} Grade"] = w['text']

    if mark_lines:
        total_line = mark_lines[-1]
        ese_line = mark_lines[0] if len(mark_lines) > 1 else []
        ca_line = mark_lines[1] if len(mark_lines) > 2 else []
        mid_line = mark_lines[2] if len(mark_lines) == 4 else []
        
        for w in ese_line:
            subj_code = get_closest_subject(w['x0'], subjects)
            if subj_code: student[f"{subj_code} ESE"] = w['text']
            
        for w in ca_line:
            subj_code = get_closest_subject(w['x0'], subjects)
            if subj_code: student[f"{subj_code} CA"] = w['text']
            
        for w in mid_line:
            subj_code = get_closest_subject(w['x0'], subjects)
            if subj_code: student[f"{subj_code} MID"] = w['text']
            
        for w in total_line:
            if w['text'] != '|':
                subj_code = get_closest_subject(w['x0'], subjects)
                if subj_code: student[f"{subj_code} Total"] = w['text']
                
    return student

def add_institute_header(ws, title, year, df, end_column, semester='III', department='COMPUTER SCIENCE & ENGINEERING', academic_year='2025-26', show_overall=False):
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
    # Calculate footer row by adding 8 to the current max row
    footer_row = ws.max_row + 8
    
    pos_hod = 2 if end_column >= 3 else 1
    pos_dir = end_column - 1 if end_column >= 3 else end_column
    
    ws.cell(row=footer_row, column=pos_hod, value="HOD").font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)
    if end_column >= 2:
        ws.cell(row=footer_row, column=pos_dir, value="Director").font = Font(name=DEFAULT_FONT_NAME, size=DEFAULT_FONT_SIZE, bold=True)

def generate_excel_report(data, output_path, year='second', semester='III', department='COMPUTER SCIENCE & ENGINEERING', academic_year='2025-26', subject_names=None):
    if subject_names is None:
        subject_names = {}
    if not data:
        return
        
    df = pd.DataFrame(data)
    
    # Identify subject codes dynamically
    subject_codes = set()
    for col in df.columns:
        if " Grade" in col and col != "Total Grade Points":
            subject_codes.add(col.split(" Grade")[0])
    subject_codes = sorted(list(subject_codes))
    
    # Structure columns
    cols = ['Enrollment No', 'Student Name']
    for code in subject_codes:
        cols.extend([f"{code} ESE", f"{code} CA", f"{code} MID", f"{code} Total", f"{code} Grade"])
    cols.extend(['SGPA', 'Result', 'Total Marks'])
    
    # Ensure all columns exist
    for col in cols:
        if col not in df.columns:
            df[col] = ""
            
    df = df[cols]
    
    wb = Workbook()
    
    # -----------------------------
    # 1. Subject Wise Report (Main)
    # -----------------------------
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
        if cell.value in ['Enrollment No', 'Student Name']:
            cell.fill = fill_info
        elif cell.value in ['SGPA', 'Result', 'Total Marks']:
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

    # -----------------------------
    # 2. Toppers List
    # -----------------------------
    ws_toppers = wb.create_sheet("Topper list")
    df_passed = df[df['Result'] == 'PASS'].copy()
    if not df_passed.empty and 'SGPA' in df_passed.columns:
        df_passed['SGPA'] = pd.to_numeric(df_passed['SGPA'], errors='coerce')
        df_toppers = df_passed.sort_values(by='SGPA', ascending=False).head(10)
        
        add_institute_header(ws_toppers, "RESULT ANALYSIS\nList of Toppers", year, df, 5, semester, department, academic_year)
        
        ws_toppers.append(['Rank', 'Enrollment No', 'Student Name', 'SGPA', 'Total Marks'])
        header_row_idx = ws_toppers.max_row
        for cell in ws_toppers[header_row_idx]:
            cell.font = header_font
            cell.alignment = align_center
            cell.border = border
            cell.fill = fill_info
            
        for idx, row in enumerate(dataframe_to_rows(df_toppers[['Enrollment No', 'Student Name', 'SGPA', 'Total Marks']], index=False, header=False), 1):
            ws_toppers.append([idx] + row)
            
        for row in ws_toppers.iter_rows(min_row=header_row_idx + 1, max_row=ws_toppers.max_row):
             for cell in row:
                  cell.border = border
                  # Left-align the Enrollment No (Column 2) and Student Name (Column 3)
                  if cell.column in [2, 3]:
                      cell.alignment = Alignment(horizontal='left', vertical='center')
                  else:
                      cell.alignment = align_center
                  cell.font = default_font
                  
        add_institute_footer(ws_toppers, 5)

    # -----------------------------
    # 3. Pass Fail Status
    # -----------------------------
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
    
    # -----------------------------
    # 4. Subject Analysis
    # -----------------------------
    ws_sub = wb.create_sheet("subject wise")
    
    headers = [
        "Subject Code", 
        "Subject Name",
        "Total Appeared", 
        "EX (91-100)", 
        "AA (86-90)", 
        "AB (81-85)", 
        "BB (76-80)", 
        "BC (71-75)", 
        "CC (66-70)", 
        "CD (61-65)", 
        "DD (56-60)", 
        "DE (51-55)", 
        "EE (40-50)", 
        "FF", 
        "PASS", 
        "%"
    ]
    
    add_institute_header(ws_sub, "SUBJECTWISE RESULT ANALYSIS", year, df, len(headers), semester, department, academic_year, show_overall=True)
    
    ws_sub.append(headers)
    header_row_idx = ws_sub.max_row
    
    for cell in ws_sub[header_row_idx]:
        cell.font = header_font
        cell.alignment = align_center
        cell.border = border
        cell.fill = fill_info
    
    grade_list = ['EX', 'AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'DE', 'EE', 'FF']
    
    for code in subject_codes:
        grade_col = f"{code} Grade"
        if grade_col in df.columns:
            grades = df[grade_col].dropna().astype(str).str.strip().str.upper()
            
            appeared = len(grades[grades != ''])
            if appeared == 0:
                continue
                
            counts = {g: 0 for g in grade_list}
            for g in grades:
                # Handle possible whitespace or weird characters
                clean_g = ''.join(filter(str.isalpha, g))
                if clean_g in counts:
                    counts[clean_g] += 1
                    
            passed = sum(counts[g] for g in ['EX', 'AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'DE', 'EE'])
            pass_pct = round((passed / appeared * 100), 2) if appeared > 0 else 0
            
            subj_name = subject_names.get(code, "")
            if not subj_name:
                for k, v in subject_names.items():
                    if code.startswith(k):
                        subj_name = v
                        break
            
            row_data = [
                code,
                subj_name,
                appeared,
                counts['EX'],
                counts['AA'],
                counts['AB'],
                counts['BB'],
                counts['BC'],
                counts['CC'],
                counts['CD'],
                counts['DD'],
                counts['DE'],
                counts['EE'],
                counts['FF'],
                passed,
                f"{pass_pct}%"
            ]
            
            ws_sub.append(row_data)

    for row in ws_sub.iter_rows(min_row=header_row_idx + 1, max_row=ws_sub.max_row):
        for cell in row:
             cell.border = border
             cell.alignment = align_center
             cell.font = default_font
             
    add_institute_footer(ws_sub, len(headers))

    # Auto-adjust column widths for all sheets
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        for col_idx, col in enumerate(sheet.columns, 1):
            max_length = 0
            col_letter = get_column_letter(col_idx)
            for cell in col:
                if cell.value is not None:
                    try:
                        cell_text = str(cell.value)
                        # Ignore massive merged headers (like the 80+ char institute name) 
                        # so they don't incorrectly stretch Column A
                        if len(cell_text) > max_length and len(cell_text) < 50:
                            max_length = len(cell_text)
                    except:
                        pass
            
            # Extra padding to account for Bold fonts and uppercase letters
            adjusted_width = max_length + 4
            
            # Min 16 ensures subject codes like "BTCOC301 ESE" don't get wrapped/cut off
            # Max 40 prevents any column from becoming unreasonably wide
            adjusted_width = min(max(adjusted_width, 16), 40)
            
            sheet.column_dimensions[col_letter].width = adjusted_width

    wb.save(output_path)
    return output_path

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        pdf_path = sys.argv[1]
    else:
        pdf_path = r"C:\Users\askol\Desktop\newproject\backend\instance\uploads\Bachelor_of_Technology_Computer_Science_and_Engineering_5DECEMBER_2025_-_CR_Report.pdf"
    
    output_xlsx = "final_result.xlsx"
    print(f"Parsing PDF: {pdf_path}")
    data, subject_names = parse_dbatu_pdf(pdf_path)
    if data:
        generate_excel_report(data, output_xlsx, subject_names=subject_names)
        print(f"Successfully generated {output_xlsx} with {len(data)} records.")
    else:
        print("No data extracted.")
