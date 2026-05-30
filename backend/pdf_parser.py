import re
import pandas as pd
import pdfplumber


def parse_supplementary_pdf(file_path):
    all_data = []
    headers = None
    
    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            if not tables:
                continue
                
            for table in tables:
                for row in table:
                    row = [str(cell).replace('\n', ' ').strip() if cell else '' for cell in row]
                    
                    if not headers and 'HTNO' in row:
                        headers = row
                        continue
                    
                    if headers and row[0] != 'HTNO' and any(row):
                        if len(row) == len(headers):
                            row_dict = dict(zip(headers, row))
                            all_data.append(row_dict)
                            
    return all_data

def parse_dbatu_pdf(file_path):
    students_data = []
    
    # Regex to match the start of a student block
    # Matches: PRN, optional gender like (F), Name, College Code with hyphen
    prn_pattern = re.compile(r'^(\d{12,16})\s+(?:\([A-Z]\)\s*)?([A-Z\s]+?)\s+\d{4,5}\s+-')
    
    # To store subject headers found on the page
    page_subjects = []
    current_student = {}

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            # layout=True helps preserve tabular visual structure
            try:
                text = page.extract_text(layout=True)
            except Exception:
                text = None
                
            if not text:
                text = page.extract_text()
            if not text:
                continue
                
            lines = text.split('\n')
            
            i = 0
            while i < len(lines):
                line = lines[i].strip()
                
                # 1. Attempt to capture Subject Codes from the header
                if 'BT' in line and not page_subjects:
                    words = line.split()
                    subj_words = [w for w in words if re.match(r'^[A-Z]{2,5}\d{3,5}[A-Z]?$', w)]
                    # Usually there are multiple subjects in the header line
                    if len(subj_words) >= 4:
                        page_subjects = subj_words
                
                # 2. Check for the start of a student record
                prn_match = prn_pattern.search(line)
                if prn_match:
                    if current_student:
                        students_data.append(current_student)
                        current_student = {}
                        
                    prn = prn_match.group(1)
                    name = prn_match.group(2).strip()
                    
                    # Status is typically the last word on the PRN line
                    status = line.split()[-1]
                    if status not in ['PASS', 'FAIL', 'ATKT', 'PROMOTED']:
                        # Try to find it by regex if not cleanly split
                        status_match = re.search(r'(PASS|FAIL|ATKT|PROMOTED)', line)
                        status = status_match.group(1) if status_match else 'UNKNOWN'
                        
                    current_student = {
                        'PRN': prn,
                        'Student Name': name,
                        'Status': status
                    }
                    
                    # The next ~10-15 lines contain marks, SGPA, and Total
                    block_lines = []
                    for j in range(1, 15):
                        if i + j < len(lines):
                            next_line = lines[i + j].strip()
                            # Stop if we hit the next student's PRN
                            if prn_pattern.search(next_line):
                                break
                            block_lines.append(next_line)
                            
                    if len(block_lines) > 0:
                        # SGPA is usually at the end of the first line
                        sgpa_match = re.search(r'(\d+\.\d{2})\s*$', block_lines[0])
                        if sgpa_match:
                            current_student['SGPA'] = sgpa_match.group(1)

                    # Look for Total Marks in the first few lines of the block
                    for bline in block_lines[:8]:
                        if 'Total Marks' not in current_student:
                            total_match = re.search(r'^\s*(\d{3,4})\s*$', bline)
                            if total_match:
                                current_student['Total Marks'] = total_match.group(1)
                            
                    # Find the subject marks line
                    # The subject marks line comes before the grades line (which contains '/')
                    # It consists of numbers (like 067, 054) and maybe AB/FF.
                    last_valid_marks = None
                    grades_words = None
                    for bline in block_lines:
                        if '/' in bline and any(c.isdigit() for c in bline):
                            grades_words = bline.split()
                            break # Reached the grades line, marks line is before this
                        
                        words = bline.split()
                        # A valid marks line has multiple 2/3 digit numbers or AB/FF/ZOO
                        valid_marks = [w for w in words if re.match(r'^(\d{1,3}|AB|FF|ZOO|EX|AU)$', w)]
                        # It should be purely numbers (allow 1 or 2 non-number words at most, like 'AU')
                        if len(valid_marks) >= 4 and len(valid_marks) >= len(words) - 2:
                            last_valid_marks = valid_marks
                            
                    if last_valid_marks:
                        aligned_marks = []
                        if grades_words:
                            marks_idx = 0
                            for grade in grades_words:
                                if grade == 'AU':
                                    aligned_marks.append('AU')
                                    if marks_idx < len(last_valid_marks) and last_valid_marks[marks_idx] == 'AU':
                                        marks_idx += 1
                                else:
                                    if marks_idx < len(last_valid_marks):
                                        aligned_marks.append(last_valid_marks[marks_idx])
                                        marks_idx += 1
                                    else:
                                        aligned_marks.append(None)
                        else:
                            aligned_marks = last_valid_marks

                        for idx, mk in enumerate(aligned_marks):
                            if mk is not None:
                                subj_name = page_subjects[idx] if idx < len(page_subjects) else f"Subject_{idx+1}"
                                current_student[subj_name] = mk
                            
                    i += 4 # Skip ahead to avoid redundant processing
                    continue
                i += 1

    if current_student:
        students_data.append(current_student)

    return students_data

def export_to_csv(students_data, output_path):
    if not students_data:
        df = pd.DataFrame(columns=['PRN', 'Student Name', 'SGPA', 'Status', 'Total Marks'])
    else:
        df = pd.DataFrame(students_data)
        
        # Check if it's supplementary data
        if 'HTNO' in df.columns:
            # Just export it as is, or with specific columns if needed
            # The columns are already in a good tabular format from the PDF
            pass
        else:
            first_cols = ['PRN', 'Student Name']
            last_cols = ['Total Marks', 'SGPA', 'Status']
            
            subject_cols = [col for col in df.columns if col not in first_cols and col not in last_cols]
            first_cols = [c for c in first_cols if c in df.columns]
            last_cols = [c for c in last_cols if c in df.columns]
            
            df = df[first_cols + subject_cols + last_cols]

    df.to_csv(output_path, index=False)
    return output_path
