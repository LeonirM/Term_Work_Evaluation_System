import os
import re
import logging
import pandas as pd
import pdfplumber
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter

# Set up logger
logger = logging.getLogger("dbatu_extractor")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s')
    handler.setFormatter(formatter)
    logger.addHandler(handler)
logger.setLevel(logging.INFO)

DEFAULT_FONT_NAME = 'Times New Roman'
DEFAULT_FONT_SIZE = 12


def extract_subject_names_legend(pdf):
    """
    Extracts subject codes, names, and credits from the top legend
    which is typically present on Page 1 of DBATU result PDFs.
    Format: 'CODE : NAME (Credit :X )'
    """
    subject_names = {}
    subject_credits = {}
    
    for page in pdf.pages[:3]:
        text = page.extract_text()
        if not text:
            continue
        code_pattern = r'(?![0-9]+\s*:)(?![A-Z]+\s*:)[A-Z0-9\-]{4,16}'
        full_pattern = rf'({code_pattern})\s*:\s*(.*?)(?=\s*(?:{code_pattern}\s*:|Seat No\.|\n\s*EXAMINATION|$))'
        matches = re.findall(full_pattern, text, re.DOTALL)
        for code, name in matches:
            code_clean = code.strip()
            # Extract credit if present
            cr_match = re.search(r'\(Credit\s*:\s*(\d+)\s*\)', name)
            if cr_match:
                subject_credits[code_clean] = int(cr_match.group(1))
            name_clean = re.sub(r'\s*\(Credit\s*:\s*\d+\s*\)\s*', '', name).strip()
            name_clean = name_clean.replace('\ufffd', '-').replace('\n', ' ')
            if code_clean not in subject_names:
                subject_names[code_clean] = name_clean
                
        if subject_names:
            break
            
    return subject_names, subject_credits


def detect_table_structure(page, subject_names):
    """
    Analyzes page 1 table header to determine:
    1. Subject columns and their horizontal center coordinates in visual left-to-right order.
    2. Vertical evaluation row schema (CA, Theory ESE, Lab ESE, Mid tests, Total, etc.).
    """
    words = page.extract_words()
    if not words:
        return [], []
        
    lines = []
    for w in sorted(words, key=lambda x: (x['top'], x['x0'])):
        placed = False
        for line in lines:
            if abs(line[0]['top'] - w['top']) <= 3.5:
                line.append(w)
                placed = True
                break
        if not placed:
            lines.append([w])
    for l in lines:
        l.sort(key=lambda x: x['x0'])

    # Find the line containing subject codes, CREDIT line, and first student PRN
    subj_line_idx = -1
    credit_idx = -1
    first_prn_idx = -1
    
    for idx, l in enumerate(lines):
        txt = " ".join([w['text'] for w in l])
        if "CREDIT" in txt and credit_idx == -1:
            credit_idx = idx
        if re.match(r'^\d{12,16}$', l[0]['text']) and first_prn_idx == -1:
            first_prn_idx = idx
        if "Credit" not in txt and "SEMESTER" not in txt and "EXAMINATION" not in txt and subj_line_idx == -1:
            code_words = [w for w in l if re.match(r'^(?=.*[A-Z])(?=.*\d)[A-Z0-9\-]{4,16}$', w['text'])]
            if len(code_words) >= 4:
                subj_line_idx = idx

    if subj_line_idx == -1 or first_prn_idx == -1:
        return [], []

    # Parse subject columns
    subjects = []
    header_subjs = lines[subj_line_idx]
    next_line = lines[subj_line_idx + 1] if subj_line_idx + 1 < len(lines) else []
    
    for w in header_subjs:
        if re.match(r'^(?=.*[A-Z])(?=.*\d)[A-Z0-9\-]{4,16}$', w['text']):
            code = w['text']
            # Check for wrapped suffixes on next line
            for nw in next_line:
                if (w['x0'] - 15) <= nw['x0'] <= (w['x1'] + 15) and re.match(r'^[A-Z0-9]{1,3}$', nw['text']):
                    potential = code + nw['text']
                    if potential in subject_names or any(k.startswith(potential) for k in subject_names):
                        code = potential
                        break
            # Match to full subject name key if available
            matched_code = code
            for sn in subject_names:
                if sn.startswith(code) or code.startswith(sn):
                    matched_code = sn
                    break
            subjects.append({
                'code': matched_code,
                'x0': w['x0'],
                'x1': w['x1'],
                'center': (w['x0'] + w['x1']) / 2.0
            })
            
    subjects.sort(key=lambda s: s['center'])

    # Parse vertical schema rows
    schema = []
    seen_ese = 0
    seen_mid = 0
    start_r = credit_idx + 1 if credit_idx != -1 else subj_line_idx + 2
    for idx in range(start_r, first_prn_idx):
        l = lines[idx]
        left_words = [w['text'] for w in l if w['x0'] < 100]
        label = " ".join(left_words)
        row_type = None
        if "CA TOTAL" in label or "CA INTERNAL" in label:
            row_type = "CA"
        elif "EXT TOTAL" in label or "ESE TOTAL" in label:
            seen_ese += 1
            row_type = "ESE_THEORY" if seen_ese == 1 else "ESE_LAB"
        elif "MID INTERNAL" in label:
            seen_mid += 1
            row_type = f"MID_{seen_mid}"
        elif "INT TOTAL" in label:
            row_type = "INT_TOTAL"
        elif "TOTAL" in label:
            row_type = "TOTAL"
            
        if row_type:
            schema.append((row_type, label, l[0]['top']))

    return subjects, schema


def parse_dbatu_pdf(file_path, year='second'):
    """
    Extracts student records from DBATU result PDFs dynamically and accurately.
    Supports Semester 4, Semester 6, and other DBATU curriculums.
    """
    logger.info(f"Starting extraction for file: {file_path}")
    all_students = []
    
    with pdfplumber.open(file_path) as pdf:
        total_pages = len(pdf.pages)
        logger.info(f"Total pages in PDF: {total_pages}")
        
        # 1. Subject names legend from Page 1
        subject_names, subject_credits = extract_subject_names_legend(pdf)
        logger.info(f"Extracted {len(subject_names)} subjects from legend: {list(subject_names.keys())}")
        
        # 2. Detect table columns and evaluation schema from Page 1
        subjects, schema = detect_table_structure(pdf.pages[0], subject_names)
        if not subjects or not schema:
            logger.error("Failed to detect subject columns or schema on Page 1.")
            return [], {}
            
        subject_order = [s['code'] for s in subjects]
        has_two_mids = any(r[0] == "MID_2" for r in schema)
        logger.info(f"Mapped {len(subjects)} table columns: {subject_order}")
        logger.info(f"Detected evaluation row schema: {[r[0] for r in schema]}")
        
        def get_subj_for_x(x):
            best = None
            min_d = float('inf')
            for s in subjects:
                d = abs(s['center'] - x)
                if d < min_d:
                    min_d = d
                    best = s
            if min_d <= 45.0:
                return best['code']
            return None

        # 3. Process every page
        for p_idx, page in enumerate(pdf.pages):
            words = page.extract_words()
            if not words:
                logger.warning(f"Page {p_idx + 1}: No words extracted.")
                continue
                
            lines = []
            for w in sorted(words, key=lambda x: (x['top'], x['x0'])):
                placed = False
                for line in lines:
                    if abs(line[0]['top'] - w['top']) <= 3.5:
                        line.append(w)
                        placed = True
                        break
                if not placed:
                    lines.append([w])
            for l in lines:
                l.sort(key=lambda x: x['x0'])
                
            student_starts = []
            for idx, l in enumerate(lines):
                if re.match(r'^\d{12,16}$', l[0]['text']):
                    student_starts.append((idx, l[0]['text'], l[0]['top']))
                    
            logger.debug(f"Page {p_idx + 1}: Found {len(student_starts)} student records.")
            
            for s_idx, (l_idx, prn, s_top) in enumerate(student_starts):
                next_top = student_starts[s_idx + 1][2] if s_idx + 1 < len(student_starts) else 770.0
                st_words = [w for w in words if s_top <= w['top'] < next_top]
                
                # Student PRN line
                prn_line = lines[l_idx]
                name_words = []
                for w in prn_line[1:]:
                    if re.match(r'^\d{4,5}$', w['text']):
                        break
                    name_words.append(w['text'])
                clean_name = re.sub(r'^\([FM]\)\s*', '', " ".join(name_words)).strip()
                
                # Student Result status
                result = 'UNKNOWN'
                for w in reversed(prn_line):
                    if w['text'] in ['PASS', 'FAIL', 'ATKT', 'PROMOTED']:
                        result = w['text']
                        break
                        
                student = {
                    'Enrollment No': prn,
                    'Student Name': clean_name,
                    'Result': result,
                    'Page': p_idx + 1
                }
                
                # Extract Right-side metrics: SGPA, Tot.GrP, Credits, Total Marks
                for w in st_words:
                    if w['x0'] > 1300:
                        delta = w['top'] - s_top
                        txt = w['text']
                        if re.match(r'^\d+\.\d{2}$', txt):
                            val = float(txt)
                            if val <= 10.0 and 'SGPA' not in student and delta < 20:
                                student['SGPA'] = val
                            elif val > 10.0 and 'Tot.GrP' not in student:
                                student['Tot.GrP'] = val
                        elif re.match(r'^\d{3,4}$', txt) and 'Total Marks' not in student:
                            if 20 <= delta <= 60:
                                student['Total Marks'] = int(txt)
                        elif re.match(r'^\d{2}\.00$', txt) and 'Credits' not in student:
                            if 20 <= delta <= 40:
                                student['Credits'] = float(txt)
                                
                # Initialize subject fields in preserved left-to-right order
                for s in subjects:
                    c = s['code']
                    student[f"{c} ESE"] = ""
                    student[f"{c} CA"] = ""
                    if has_two_mids:
                        student[f"{c} MID 1"] = ""
                        student[f"{c} MID 2"] = ""
                        student[f"{c} INT"] = ""
                    else:
                        student[f"{c} MID"] = ""
                    student[f"{c} Total"] = ""
                    student[f"{c} Grade"] = ""
                    
                # Map marks according to schema row steps (each row ~18.6 pt step)
                for k, (row_type, label, _) in enumerate(schema):
                    expected_delta = 10.7 + k * 18.6
                    row_words = [w for w in st_words if abs((w['top'] - s_top) - expected_delta) <= 7.0 and w['x0'] < 1200]
                    for w in row_words:
                        mid_x = (w['x0'] + w['x1']) / 2.0
                        scode = get_subj_for_x(mid_x)
                        if not scode:
                            continue
                        val = w['text']
                        if not re.match(r'^(\d{1,3}|AB|ZOO|AOO|AU|\|)$', val):
                            continue
                        if val == '|':
                            continue
                            
                        if row_type == "CA":
                            student[f"{scode} CA"] = val
                        elif row_type in ["ESE_THEORY", "ESE_LAB"]:
                            student[f"{scode} ESE"] = val
                        elif row_type == "MID_1":
                            if has_two_mids:
                                student[f"{scode} MID 1"] = val
                            else:
                                student[f"{scode} MID"] = val
                        elif row_type == "MID_2":
                            student[f"{scode} MID 2"] = val
                        elif row_type == "INT_TOTAL":
                            student[f"{scode} INT"] = val
                        elif row_type == "TOTAL":
                            student[f"{scode} Total"] = val

                # If has_two_mids: For subjects like MACOEM05D where INT TOTAL was not printed in PDF,
                # compute INT = MID 1 + MID 2
                if has_two_mids:
                    for s in subjects:
                        c = s['code']
                        m1 = student.get(f"{c} MID 1", "")
                        m2 = student.get(f"{c} MID 2", "")
                        cur_int = student.get(f"{c} INT", "")
                        if not cur_int and m1.isdigit() and m2.isdigit():
                            student[f"{c} INT"] = f"{int(m1) + int(m2):03d}"

                # Map Grade row
                grade_delta = 10.7 + len(schema) * 18.6
                grade_words = [w for w in st_words if abs((w['top'] - s_top) - grade_delta) <= 8.5 and w['x0'] < 1200]
                for w in grade_words:
                    mid_x = (w['x0'] + w['x1']) / 2.0
                    scode = get_subj_for_x(mid_x)
                    if not scode:
                        continue
                    txt = w['text']
                    if '/' in txt:
                        parts = txt.split('/')
                        grade = parts[1] if len(parts) >= 2 else txt
                        student[f"{scode} Grade"] = grade
                    elif txt in ['AU', 'EX', 'AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'DE', 'EE', 'FF']:
                        student[f"{scode} Grade"] = txt

                all_students.append(student)

    logger.info(f"Successfully extracted {len(all_students)} total student records from {total_pages} pages.")
    
    # Run automatic validation
    validation_report = validate_extracted_data(all_students, subjects, subject_names)
    logger.info("Validation completed. Summary: " + str(validation_report['summary']))
    
    return all_students, subject_names


def validate_extracted_data(all_students, subjects, subject_names):
    """
    Automated data validation verifying record counts, duplicate PRNs,
    marks integrity, SGPA consistency, and component summation.
    """
    total = len(all_students)
    prns = [s['Enrollment No'] for s in all_students]
    dups = [p for p in set(prns) if prns.count(p) > 1]
    unknown_res = [s for s in all_students if s['Result'] == 'UNKNOWN']
    empty_names = [s for s in all_students if not s.get('Student Name')]
    missing_totals = [s for s in all_students if 'Total Marks' not in s or not s['Total Marks']]
    pass_without_sgpa = [s for s in all_students if s['Result'] == 'PASS' and ('SGPA' not in s or not s['SGPA'])]
    fail_with_sgpa = [s for s in all_students if s['Result'] == 'FAIL' and ('SGPA' in s and s['SGPA'])]

    sum_mismatches = []
    grace_adjustments = []

    for s in all_students:
        for subj in subjects:
            c = subj['code']
            tot = s.get(f"{c} Total", "")
            ese = s.get(f"{c} ESE", "")
            ca = s.get(f"{c} CA", "")
            mid = s.get(f"{c} MID", "")
            mid1 = s.get(f"{c} MID 1", "")
            mid2 = s.get(f"{c} MID 2", "")
            int_tot = s.get(f"{c} INT", "")
            grade = s.get(f"{c} Grade", "")

            if tot and tot.isdigit():
                tot_num = int(tot)
                comp_sum = 0
                has_comp = False
                
                # Check Second Year format (MID 1, MID 2, INT, ESE)
                if mid1 or mid2 or int_tot:
                    if int_tot and int_tot.isdigit():
                        comp_sum += int(int_tot)
                        has_comp = True
                    elif (mid1 and mid1.isdigit()) or (mid2 and mid2.isdigit()):
                        if mid1 and mid1.isdigit():
                            comp_sum += int(mid1)
                        if mid2 and mid2.isdigit():
                            comp_sum += int(mid2)
                        has_comp = True
                    if ese and ese.isdigit():
                        comp_sum += int(ese)
                        has_comp = True
                else:
                    # Third Year / Lab / CA-only format: Total = ESE + CA + MID
                    for m in [ese, ca, mid]:
                        if m and m.isdigit():
                            comp_sum += int(m)
                            has_comp = True
                        
                if has_comp and comp_sum != tot_num:
                    diff = tot_num - comp_sum
                    if 1 <= diff <= 5:
                        grace_adjustments.append({
                            'PRN': s['Enrollment No'],
                            'Student Name': s['Student Name'],
                            'Subject': c,
                            'Sum': comp_sum,
                            'Total': tot_num,
                            'Grace': diff,
                            'Grade': grade
                        })
                    else:
                        sum_mismatches.append({
                            'PRN': s['Enrollment No'],
                            'Student Name': s['Student Name'],
                            'Subject': c,
                            'Sum': comp_sum,
                            'Total': tot_num
                        })

    report = {
        'total_records': total,
        'duplicate_prns': dups,
        'unknown_results': len(unknown_res),
        'empty_names': len(empty_names),
        'missing_total_marks': len(missing_totals),
        'pass_without_sgpa': len(pass_without_sgpa),
        'fail_with_sgpa': len(fail_with_sgpa),
        'sum_mismatches': sum_mismatches,
        'grace_adjustments': grace_adjustments,
        'summary': {
            'records_extracted': total,
            'duplicates': len(dups),
            'sum_mismatches': len(sum_mismatches),
            'grace_adjustments': len(grace_adjustments),
            'integrity_status': 'PASSED' if (len(dups) == 0 and len(sum_mismatches) == 0 and len(empty_names) == 0) else 'WARNING'
        }
    }
    return report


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
        logger.warning("generate_excel_report called with empty data.")
        return
        
    df = pd.DataFrame(data)
    
    # Identify subject codes in original visual table order (not arbitrary alphabetized)
    subject_codes = []
    for col in df.columns:
        if " Grade" in col and col != "Total Grade Points":
            code = col.split(" Grade")[0]
            if code not in subject_codes:
                subject_codes.append(code)
    
    # Structure columns: Enrollment No, Student Name, then each subject's actual non-empty components, then SGPA, Result, Total Marks
    cols = ['Enrollment No', 'Student Name']
    possible_comps = ['ESE', 'CA', 'MID 1', 'MID 2', 'MID', 'INT', 'Total', 'Grade']
    for code in subject_codes:
        for comp in possible_comps:
            col_name = f"{code} {comp}"
            if col_name in df.columns:
                vals = df[col_name].dropna().astype(str).str.strip()
                if (vals != "").any():
                    cols.append(col_name)
    cols.extend(['SGPA', 'Result', 'Total Marks'])
    
    # Ensure all columns exist in DataFrame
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
            matched_code = None
            for sc in subject_codes:
                if cell.value and (cell.value == sc or cell.value.startswith(sc + " ")):
                    matched_code = sc
                    break
            if matched_code:
                idx = subject_codes.index(matched_code)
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
        df_toppers = pd.DataFrame(df_passed).sort_values(by='SGPA', ascending=False).head(10)
        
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
    # 4. Subject Wise Analysis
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
                clean_g = ''.join(filter(str.isalpha, g))
                if clean_g in counts:
                    counts[clean_g] += 1
                    
            passed = sum(counts[g] for g in ['EX', 'AA', 'AB', 'BB', 'BC', 'CC', 'CD', 'DD', 'DE', 'EE'])
            pass_pct = round((passed / appeared * 100), 2) if appeared > 0 else 0
            
            subj_name = subject_names.get(code, "")
            if not subj_name:
                for k, v in subject_names.items():
                    if code.startswith(k) or k.startswith(code):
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
                        if len(cell_text) > max_length and len(cell_text) < 50:
                            max_length = len(cell_text)
                    except Exception:
                        pass
            
            adjusted_width = min(max(max_length + 4, 16), 40)
            sheet.column_dimensions[col_letter].width = adjusted_width

    wb.save(output_path)
    logger.info(f"Report successfully saved to: {output_path}")
    return output_path


if __name__ == "__main__":
    import sys
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else r"instance\uploads\Bachelor_of_Technology_Computer_Science_and_Engineering_4JUNE_2026_-_CR_Report.pdf"
    output_xlsx = sys.argv[2] if len(sys.argv) > 2 else "final_result.xlsx"
    
    print(f"Parsing DBATU PDF: {pdf_path}")
    data, subject_names = parse_dbatu_pdf(pdf_path)
    if data:
        generate_excel_report(data, output_xlsx, subject_names=subject_names)
        print(f"Successfully generated {output_xlsx} with {len(data)} records.")
    else:
        print("No data extracted.")
