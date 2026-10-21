import os
import sys
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from flask import Blueprint, request, jsonify

# Ensure backend root directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

email_bp = Blueprint('email', __name__)

OUTPUT_FOLDER = os.path.join(BASE_DIR, 'instance', 'outputs')

@email_bp.route('/send', methods=['POST'])
def send_email():
    try:
        data = request.json or {}
        recipient_email = data.get('email')
        filename = data.get('filename')
        
        if not recipient_email or not filename:
            return jsonify({'error': 'Email and filename are required'}), 400
            
        # Prevent directory traversal but keep original filename (don't mangle spaces)
        safe_filename = os.path.basename(filename)
        filepath = os.path.join(OUTPUT_FOLDER, safe_filename)
        
        if not os.path.exists(filepath):
            return jsonify({'error': 'Report file not found. Please generate it first.'}), 404
            
        # Get credentials from environment variables (fallback for testing)
        sender_email = os.environ.get('SMTP_EMAIL', 'ashkolhe65@gmail.com')
        sender_password = os.environ.get('SMTP_PASSWORD', 'dqnj cwhs ecgz ocap')
        smtp_server = os.environ.get('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.environ.get('SMTP_PORT', 587))
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = recipient_email
        msg['Subject'] = f"DBATU Extractor - Generated Report ({filename})"
        
        body = "Please find the attached generated academic report from the DBATU Extractor Tool.\n\nRegards,\nDataExtractor System"
        msg.attach(MIMEText(body, 'plain'))
        
        # Attach file
        with open(filepath, "rb") as attachment:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(attachment.read())
            
        encoders.encode_base64(part)
        part.add_header(
            "Content-Disposition",
            f"attachment; filename= {filename}",
        )
        msg.attach(part)
        
        # In a real scenario, this would send. If credentials are dummy, it will fail gracefully.
        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(sender_email, sender_password)
            text = msg.as_string()
            server.sendmail(sender_email, recipient_email, text)
            server.quit()
            return jsonify({'message': 'Email sent successfully!'}), 200
        except Exception as smtp_e:
            print("SMTP Error:", smtp_e)
            return jsonify({'error': 'Failed to connect to SMTP server. Ensure credentials in .env are correct.'}), 500
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Failed to send email: {str(e)}'}), 500
