import os
import sys

# Ensure backend root directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Blueprint, request, jsonify, send_file
from werkzeug.utils import secure_filename
try:
    from pdf_parser import parse_supplementary_pdf
    from dbatu_extractor import parse_dbatu_pdf as parse_regular, generate_excel_report
    from excel_to_pdf import convert_excel_to_pdf
    from models import history_collection
except ImportError:
    from backend.pdf_parser import parse_supplementary_pdf
    from backend.dbatu_extractor import parse_dbatu_pdf as parse_regular, generate_excel_report
    from backend.excel_to_pdf import convert_excel_to_pdf
    from backend.models import history_collection
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import datetime

def record_history(user_id, filename, conv_type, status):
    if user_id:
        history_collection.insert_one({
            'user_id': user_id,
            'file_name': filename,
            'conversion_type': conv_type,
            'status': status,
            'created_at': datetime.utcnow()
        })

pdf_upload_bp = Blueprint('pdf_upload', __name__)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'instance', 'uploads')
OUTPUT_FOLDER = os.path.join(BASE_DIR, 'instance', 'outputs')

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

@pdf_upload_bp.route('/excel-to-pdf', methods=['POST'])
@jwt_required(optional=True)
def handle_excel_to_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and (file.filename.lower().endswith('.xlsx') or file.filename.lower().endswith('.xls')):
        filename = secure_filename(file.filename or '')
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        try:
            base_name = filename.rsplit('.', 1)[0]
            output_filename = f'{base_name}_converted.pdf'
            output_filepath = os.path.join(OUTPUT_FOLDER, output_filename)
            
            success = convert_excel_to_pdf(filepath, output_filepath)
            
            if not success:
                return jsonify({'error': 'Failed to convert Excel to PDF.'}), 500
                
            user_id = get_jwt_identity()
            record_history(user_id, filename, 'Excel to PDF', 'Success')
            return send_file(
                output_filepath, 
                as_attachment=True, 
                download_name=output_filename,
                mimetype='application/pdf'
            )
        except Exception as e:
            return jsonify({'error': f'Failed to process file: {str(e)}'}), 500
            
    return jsonify({'error': 'Invalid file format. Please upload an Excel file.'}), 400

@pdf_upload_bp.route('/', methods=['POST'])
@jwt_required(optional=True)
def upload_pdf():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part in the request'}), 400
        
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if file and (file.filename.lower().endswith('.pdf') or file.filename.lower().endswith('.xlsx') or file.filename.lower().endswith('.xls')):
        filename = secure_filename(file.filename or '')
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        
        try:
            # Get result type, year, semester, department, and academic year from form data
            result_type = request.form.get('resultType', 'regular')
            year = request.form.get('year', 'second')
            semester = request.form.get('semester', 'III')
            department = request.form.get('department', 'COMPUTER SCIENCE & ENGINEERING')
            academic_year = request.form.get('academicYear', '2025-26')
            
            if file.filename.lower().endswith('.xlsx') or file.filename.lower().endswith('.xls'):
                from excel_parser import parse_fy_excel, generate_fy_excel_report
                students_data, subject_names = parse_fy_excel(filepath)
                
                if not students_data:
                    return jsonify({'error': 'No student data could be extracted from the Excel file.'}), 400
                    
                base_name = filename.rsplit('.', 1)[0]
                output_filename = f'{base_name}_{year}_year_extracted.xlsx'
                output_filepath = os.path.join(OUTPUT_FOLDER, output_filename)
                
                generate_fy_excel_report(students_data, output_filepath, year, semester, department, academic_year, subject_names=subject_names)
                
                user_id = get_jwt_identity()
                record_history(user_id, filename, 'Excel to Excel', 'Success')
                return send_file(
                    output_filepath, 
                    as_attachment=True, 
                    download_name=output_filename,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
            elif result_type == 'supplementary':
                # 1. Parse PDF
                students_data = parse_supplementary_pdf(filepath)
                
                if not students_data:
                    return jsonify({'error': 'No student data could be extracted.'}), 400
                    
                # 2. Export to Excel
                import pandas as pd
                df = pd.DataFrame(students_data)
                output_filename = filename.replace('.pdf', f'_{year}_year_extracted.xlsx')
                output_filepath = os.path.join(OUTPUT_FOLDER, output_filename)
                df.to_excel(output_filepath, index=False)
                
                # Apply basic formatting to supplementary excel
                from openpyxl import load_workbook
                from openpyxl.styles import Alignment, Font, Border, Side
                from openpyxl.utils import get_column_letter
                
                try:
                    wb = load_workbook(output_filepath)
                    ws = wb.active
                    
                    align_center = Alignment(horizontal='center', vertical='center')
                    align_left = Alignment(horizontal='left', vertical='center')
                    header_font = Font(bold=True)
                    border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
                    
                    # Format headers
                    for cell in ws[1]:
                        cell.font = header_font
                        cell.alignment = align_center
                        cell.border = border
                        
                    # Format data and auto-adjust widths
                    for col_idx, col in enumerate(ws.columns, 1):
                        max_length = 0
                        col_letter = get_column_letter(col_idx)
                        header_val = str(col[0].value) if col[0].value else ""
                        
                        is_name_col = "name" in header_val.lower()
                        
                        for cell in col:
                            if cell.row > 1:
                                if is_name_col:
                                    cell.alignment = align_left
                                else:
                                    cell.alignment = align_center
                                cell.border = border
                                    
                            if cell.value is not None:
                                try:
                                    cell_text = str(cell.value)
                                    if len(cell_text) > max_length:
                                        max_length = len(cell_text)
                                except Exception:
                                    pass
                                    
                        adjusted_width = min(max(max_length + 4, 12), 40)
                        ws.column_dimensions[col_letter].width = adjusted_width
                        
                    wb.save(output_filepath)
                except Exception as format_e:
                    print("Could not format supplementary excel:", format_e)
                
                user_id = get_jwt_identity()
                record_history(user_id, filename, 'PDF to Excel', 'Success')
                return send_file(
                    output_filepath, 
                    as_attachment=True, 
                    download_name=output_filename,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
            else:
                # 1. Parse Regular DBATU PDF
                students_data, subject_names = parse_regular(filepath, year)
                
                if not students_data:
                    return jsonify({'error': 'No student data could be extracted.'}), 400
                    
                # 2. Export to Excel
                output_filename = filename.replace('.pdf', f'_{year}_year_extracted.xlsx')
                output_filepath = os.path.join(OUTPUT_FOLDER, output_filename)
                generate_excel_report(students_data, output_filepath, year, semester, department, academic_year, subject_names=subject_names)
                
                user_id = get_jwt_identity()
                record_history(user_id, filename, 'PDF to Excel', 'Success')
                return send_file(
                    output_filepath, 
                    as_attachment=True, 
                    download_name=output_filename,
                    mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return jsonify({'error': f'Failed to process PDF: {str(e)}'}), 500
            
    return jsonify({'error': 'Invalid file format. Please upload a PDF or Excel file.'}), 400

@pdf_upload_bp.route('/preview', methods=['POST'])
def preview_data():
    files = request.files.getlist('file')
    if not files or all(f.filename == '' for f in files):
        return jsonify({'error': 'No selected files'}), 400
        
    result_type = request.form.get('resultType', 'regular')
    year = request.form.get('year', 'second')
    
    all_students_data = []
    all_subject_names = {}
    
    try:
        for file in files:
            if not file.filename: continue
            
            filename = secure_filename(file.filename or '')
            filepath = os.path.join(UPLOAD_FOLDER, filename)
            file.save(filepath)
            
            if file.filename.lower().endswith('.xlsx') or file.filename.lower().endswith('.xls'):
                from excel_parser import parse_fy_excel
                students_data, subject_names = parse_fy_excel(filepath)
                if students_data:
                    all_students_data.extend(students_data)
                    all_subject_names.update(subject_names)
            elif result_type == 'supplementary':
                students_data = parse_supplementary_pdf(filepath)
                if students_data:
                    all_students_data.extend(students_data)
            else:
                students_data, subject_names = parse_regular(filepath, year)
                if students_data:
                    all_students_data.extend(students_data)
                    all_subject_names.update(subject_names)
                    
        if not all_students_data:
            return jsonify({'error': 'No data could be extracted from the provided files.'}), 400
            
        return jsonify({
            'students_data': all_students_data,
            'subject_names': all_subject_names
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Failed to process files: {str(e)}'}), 500

@pdf_upload_bp.route('/generate', methods=['POST'])
@jwt_required(optional=True)
def generate_from_json():
    try:
        data = request.json
        if not data or 'students_data' not in data:
            return jsonify({'error': 'No data provided'}), 400
            
        students_data = data['students_data']
        subject_names = data.get('subject_names', {})
        result_type = data.get('resultType', 'regular')
        year = data.get('year', 'second')
        semester = data.get('semester', 'III')
        department = data.get('department', 'COMPUTER SCIENCE & ENGINEERING')
        academic_year = data.get('academicYear', '2025-26')
        is_fy_excel = data.get('is_fy_excel', False)
        
        output_filename = data.get('output_filename', f'generated_{year}_year_report.xlsx')
        output_filepath = os.path.join(OUTPUT_FOLDER, output_filename)
        
        if is_fy_excel:
            from excel_parser import generate_fy_excel_report
            generate_fy_excel_report(students_data, output_filepath, year, semester, department, academic_year, subject_names=subject_names)
        elif result_type == 'supplementary':
            import pandas as pd
            df = pd.DataFrame(students_data)
            df.to_excel(output_filepath, index=False)
            # basic format
            try:
                from openpyxl import load_workbook
                from openpyxl.styles import Alignment, Font, Border, Side
                wb = load_workbook(output_filepath)
                ws = wb.active
                align_center = Alignment(horizontal='center', vertical='center')
                header_font = Font(bold=True)
                border = Border(left=Side(style='thin'), right=Side(style='thin'), top=Side(style='thin'), bottom=Side(style='thin'))
                for cell in ws[1]:
                    cell.font = header_font
                    cell.alignment = align_center
                    cell.border = border
                wb.save(output_filepath)
            except Exception as e:
                print("Formatting failed", e)
        else:
            generate_excel_report(students_data, output_filepath, year, semester, department, academic_year, subject_names=subject_names)
            
        try:
            from models import ExtractedReport
            # Count passes/fails
            pass_c = 0
            fail_c = 0
            for student in students_data:
                status = str(student.get('status') or student.get('Status') or student.get('Result') or student.get('result') or '').upper()
                if 'PASS' in status: pass_c += 1
                elif 'FAIL' in status or 'ATKT' in status: fail_c += 1

            new_report = ExtractedReport(
                year=year,
                semester=semester,
                department=department,
                academic_year=academic_year,
                result_type=result_type,
                total_students=len(students_data),
                pass_count=pass_c,
                fail_count=fail_c
            )
            new_report.set_report_data({'students_data': students_data, 'subject_names': subject_names})
            new_report.save()
        except Exception as db_err:
            print("Failed to save to DB:", db_err)
            
        user_id = get_jwt_identity()
        conv_type = 'Excel to Excel' if is_fy_excel else 'PDF to Excel'
        record_history(user_id, output_filename, conv_type, 'Success')

        return send_file(
            output_filepath, 
            as_attachment=True, 
            download_name=output_filename,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Failed to generate report: {str(e)}'}), 500

