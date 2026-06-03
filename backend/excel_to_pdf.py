import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import os

def convert_excel_to_pdf(excel_path, output_pdf_path):
    """
    Converts an Excel file to a basic PDF table using pandas and reportlab.
    """
    try:
        # Read Excel using pandas without header to check structure
        df_check = pd.read_excel(excel_path, header=None)
        
        # Replace NaN with empty string
        df_check = df_check.fillna('')
        
        header_idx = 0
        first_cell = str(df_check.iloc[0, 0]).upper()
        
        # If it looks like our generated report, find the actual header row
        if 'MSPM' in first_cell or 'RESULT ANALYSIS' in first_cell:
            for idx, row in df_check.iterrows():
                row_str = " ".join([str(cell).upper() for cell in row.values])
                if "ERN" in row_str and "PRN" in row_str:
                    header_idx = idx
                    break
                    
        # Re-read with correct header
        if header_idx > 0:
            df = pd.read_excel(excel_path, skiprows=header_idx)
        else:
            df = pd.read_excel(excel_path)
            
        df = df.fillna('')
        
        # Convert DataFrame to a list of lists for ReportLab
        cleaned_columns = [
            '' if str(col).startswith('Unnamed:') else str(col) 
            for col in df.columns
        ]
        
        styles = getSampleStyleSheet()
        normal_style = styles['Normal']
        normal_style.fontSize = 8
        normal_style.leading = 10
        normal_style.alignment = 1 # Center
        
        header_style = styles['Normal'].clone('HeaderStyle')
        header_style.fontSize = 9
        header_style.leading = 11
        header_style.fontName = 'Helvetica-Bold'
        header_style.textColor = colors.whitesmoke
        header_style.alignment = 1 # Center
        
        data = []
        
        # Header row
        header_row = [Paragraph(col, header_style) for col in cleaned_columns]
        data.append(header_row)
        
        # Data rows
        for index, row in df.iterrows():
            para_row = [Paragraph(str(item), normal_style) for item in row.tolist()]
            data.append(para_row)
            
        # Create PDF document (Landscape A3 to fit more columns)
        doc = SimpleDocTemplate(output_pdf_path, pagesize=landscape(A3))
        elements = []
        
        title = Paragraph(f"Data Extractor - Excel to PDF Report", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Calculate column widths
        page_width, page_height = landscape(A3)
        usable_width = page_width - 72 # 36 point margins on each side
        num_cols = len(cleaned_columns)
        col_widths = [usable_width / num_cols] * num_cols if num_cols > 0 else None
        
        # Create table
        table = Table(data, colWidths=col_widths, repeatRows=1)
        
        # Add style
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e11d48')), # Primary red header
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('TOPPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('GRID', (0, 0), (-1, -1), 1, colors.lightgrey)
        ])
        
        # Alternate row colors
        for i in range(1, len(data)):
            if i % 2 == 0:
                style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f8fafc'))
                
        table.setStyle(style)
        
        # Add table to elements
        elements.append(table)
        
        # Build PDF
        doc.build(elements)
        
        return True
    except Exception as e:
        print(f"Error converting Excel to PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return False
