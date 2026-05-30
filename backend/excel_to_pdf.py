import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import os

def convert_excel_to_pdf(excel_path, output_pdf_path):
    """
    Converts the first sheet of an Excel file to a basic PDF table using pandas and reportlab.
    """
    try:
        # Read Excel using pandas
        df = pd.read_excel(excel_path)
        
        # Replace NaN with empty string
        df = df.fillna('')
        
        # Convert DataFrame to a list of lists for ReportLab
        # Header row - clean up "Unnamed" columns that come from merged cells in Excel
        cleaned_columns = [
            '' if str(col).startswith('Unnamed:') else str(col) 
            for col in df.columns
        ]
        data = [cleaned_columns]
        
        # Data rows
        for index, row in df.iterrows():
            # Convert all elements to string to avoid reportlab errors
            data.append([str(item) for item in row.tolist()])
            
        # Create PDF document (Landscape to fit more columns)
        doc = SimpleDocTemplate(output_pdf_path, pagesize=landscape(letter))
        elements = []
        
        styles = getSampleStyleSheet()
        title = Paragraph(f"Data Extractor - Excel to PDF Report", styles['Title'])
        elements.append(title)
        elements.append(Spacer(1, 12))
        
        # Create table
        table = Table(data)
        
        # Add style
        style = TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e11d48')), # Primary red header
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('TEXTCOLOR', (0, 1), (-1, -1), colors.black),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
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
        return False
