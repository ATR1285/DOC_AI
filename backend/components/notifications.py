import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config import settings

logger = logging.getLogger(__name__)

class NotificationService:
    """Service to handle document-related notifications (Email, etc.)"""
    
    def __init__(self):
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user
        self.smtp_password = settings.smtp_password
        self.smtp_from = settings.smtp_from
        
        self.enabled = all([self.smtp_host, self.smtp_user, self.smtp_password])
        if not self.enabled:
            logger.warning("SMTP settings missing. Notifications will be logged to console only.")

    def send_rejection_email(self, to_email: str, filename: str, reason: str):
        """Send an email notification when a document is rejected"""
        subject = f"Document Rejected: {filename}"
        
        body_text = f"""
        Hello,

        Your document '{filename}' has been rejected by the Agentic AI Document Intelligence System.
        
        Reason for Rejection:
        {reason}
        
        Please review the document and try uploading again if necessary.
        
        Regards,
        DocAI Team
        """
        
        body_html = f"""
        <html>
        <body>
            <h3>Document Rejection Notice</h3>
            <p>Hello,</p>
            <p>Your document <strong>{filename}</strong> has been rejected by the Agentic AI Document Intelligence System.</p>
            <div style="background-color: #f8d7da; padding: 15px; border-radius: 5px; border: 1px solid #f5c6cb;">
                <strong>Reason for Rejection:</strong><br>
                {reason}
            </div>
            <p>Please review the document and try uploading again if necessary.</p>
            <br>
            <p>Regards,<br>DocAI Team</p>
        </body>
        </html>
        """

        if not self.enabled:
            print("\n" + "="*50)
            print(f"SIMULATED EMAIL TO: {to_email}")
            print(f"SUBJECT: {subject}")
            print(f"BODY:\n{body_text}")
            print("="*50 + "\n")
            return True

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.smtp_from
            msg["To"] = to_email
            
            msg.attach(MIMEText(body_text, "plain"))
            msg.attach(MIMEText(body_html, "html"))
            
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
                
            logger.info(f"Rejection email sent successfully to {to_email}")
            return True
        except Exception as e:
            logger.error(f"Failed to send rejection email to {to_email}: {e}")
            return False

# Global singleton
notification_service = NotificationService()
