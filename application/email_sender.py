"""
Email application module for sending job applications via email
"""
import os
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import Optional, Dict, List
from string import Template

from config.user_profile import USER_PROFILE
from config.settings import EMAIL_CONFIG, ASSETS_DIR
from core.database import db, JobApplication
from core.logger import logger, log_application_event


class EmailTemplateManager:
    """Manager for email templates"""
    
    def __init__(self):
        self.templates_dir = ASSETS_DIR / "templates"
        self.templates_dir.mkdir(parents=True, exist_ok=True)
        self._default_templates()
    
    def _default_templates(self):
        """Create default email templates if they don't exist"""
        
        # Default cover letter template
        default_template = """Dear Hiring Manager,

I am writing to express my strong interest in the $job_title position at $company_name.

With over 3 years of experience in backend development using Node.js, Nest.js, and various database technologies, I have successfully delivered scalable fintech and marketplace platforms. My experience includes:

• Building robust APIs and microservices using Node.js and Nest.js
• Working with SQL and NoSQL databases (PostgreSQL, MongoDB)
• Implementing CI/CD pipelines and cloud deployments
• Developing secure payment systems and escrow solutions
• Collaborating with cross-functional teams in agile environments

I am particularly drawn to this role because $company_reason. I am confident that my technical skills and passion for building scalable solutions make me a strong candidate for your team.

I have attached my resume for your review and would welcome the opportunity to discuss how I can contribute to $company_name's success.

Thank you for considering my application.

Best regards,
$full_name
$phone
LinkedIn: $linkedin
"""
        
        # Fintech-specific template
        fintech_template = """Dear Hiring Manager,

I am excited to apply for the $job_title position at $company_name. With my extensive experience in fintech backend development, I am confident in my ability to contribute to your team.

My background includes:
• Architecting backend systems for Nigerian financial ecosystems with wealth management, multi-currency FX wallets, and hybrid lending modules
• Building secure payment processing systems with escrow functionality
• Developing centralized crypto exchanges with wallet, KYC, and trade engine support
• Implementing AES-256-CBC end-to-end encryption for secure transactions
• Creating real-time money transfer systems with bank account verification

I am impressed by $company_name's work in the fintech space and would love to bring my expertise in building secure, scalable financial systems to your team.

Best regards,
$full_name
$phone
LinkedIn: $linkedin
"""
        
        # Blockchain/Web3 template
        blockchain_template = """Dear Hiring Manager,

I am writing to express my interest in the $job_title position at $company_name. My experience in blockchain development and Web3 technologies aligns well with the requirements of this role.

My relevant experience includes:
• Building decentralized crypto escrow systems using smart contracts
• Developing backends for centralized crypto exchanges
• Working with Solidity, Rust, and Move for smart contract development
• Integrating Web3.js and Ethers.js for blockchain interactions
• Implementing secure wallet systems and KYC processes

I am excited about the opportunity to work on innovative blockchain solutions at $company_name.

Best regards,
$full_name
$phone
LinkedIn: $linkedin
"""
        
        # Follow-up template
        followup_template = """Dear Hiring Manager,

I hope this message finds you well. I wanted to follow up on my application for the $job_title position at $company_name, which I submitted on $application_date.

I remain very interested in this opportunity and would welcome the chance to discuss how my skills in backend development, particularly with Node.js and Nest.js, can contribute to your team.

Please let me know if you need any additional information from me.

Thank you for your time and consideration.

Best regards,
$full_name
$phone
LinkedIn: $linkedin
"""
        
        templates = {
            "default.txt": default_template,
            "fintech.txt": fintech_template,
            "blockchain.txt": blockchain_template,
            "followup.txt": followup_template,
        }
        
        for filename, content in templates.items():
            filepath = self.templates_dir / filename
            if not filepath.exists():
                filepath.write_text(content)
                logger.info(f"Created default template: {filename}")
    
    def get_template(self, template_name: str = "default") -> str:
        """Get a template by name"""
        template_path = self.templates_dir / f"{template_name}.txt"
        
        if template_path.exists():
            return template_path.read_text()
        
        # Fallback to default
        default_path = self.templates_dir / "default.txt"
        if default_path.exists():
            return default_path.read_text()
        
        return ""
    
    def render_template(
        self, 
        template_name: str, 
        job_title: str, 
        company_name: str,
        company_reason: str = ""
    ) -> str:
        """Render a template with user data"""
        template_str = self.get_template(template_name)
        
        template = Template(template_str)
        
        return template.substitute(
            full_name=USER_PROFILE["personal_info"]["full_name"],
            email=USER_PROFILE["personal_info"]["email"],
            phone=USER_PROFILE["personal_info"]["phone"],
            linkedin=USER_PROFILE["personal_info"]["linkedin"],
            job_title=job_title,
            company_name=company_name,
            company_reason=company_reason or f"of {company_name}'s innovative approach to technology",
            application_date=""
        )


class EmailApplicationSender:
    """Sender for job application emails"""
    
    def __init__(self):
        self.template_manager = EmailTemplateManager()
        self.smtp_server = EMAIL_CONFIG["smtp_server"]
        self.smtp_port = EMAIL_CONFIG["smtp_port"]
        self.use_tls = EMAIL_CONFIG["use_tls"]
        self.sender_email = EMAIL_CONFIG["sender_email"]
        self.sender_password = EMAIL_CONFIG["sender_password"]
        self.resume_path = USER_PROFILE["resume_path"]
        
        # Track emails sent in current hour
        self._emails_sent_this_hour = 0
        self._max_emails_per_hour = EMAIL_CONFIG.get("max_emails_per_hour", 10)
    
    def send_application(
        self,
        recipient_email: str,
        job_title: str,
        company_name: str,
        template_name: str = "default",
        company_reason: str = "",
        custom_subject: str = None,
        custom_body: str = None,
        attachments: List[str] = None
    ) -> Dict:
        """
        Send a job application email
        
        Returns:
            Dict with 'success', 'message', and 'message_id' keys
        """
        # Check rate limit
        if self._emails_sent_this_hour >= self._max_emails_per_hour:
            return {
                "success": False,
                "message": f"Hourly email limit reached ({self._max_emails_per_hour})"
            }
        
        # Validate email
        if not self._validate_email(recipient_email):
            return {
                "success": False,
                "message": f"Invalid email address: {recipient_email}"
            }
        
        # Prepare email content
        if custom_body:
            body = custom_body
        else:
            body = self.template_manager.render_template(
                template_name, job_title, company_name, company_reason
            )
        
        subject = custom_subject or f"Application for {job_title} Position"
        
        # Prepare attachments
        all_attachments = attachments or []
        if self.resume_path and Path(self.resume_path).exists():
            all_attachments.append(self.resume_path)
        
        # Send email
        try:
            result = self._send_email(
                recipient_email,
                subject,
                body,
                all_attachments
            )
            
            if result["success"]:
                self._emails_sent_this_hour += 1
                
                # Log to database
                db.log_email(
                    recipient=recipient_email,
                    subject=subject,
                    status="sent"
                )
                
                log_application_event(
                    "INFO",
                    f"Application email sent to {company_name} for {job_title}",
                    "email_sender",
                    {"recipient": recipient_email}
                )
            
            return result
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Failed to send email: {error_msg}")
            
            # Log failure
            db.log_email(
                recipient=recipient_email,
                subject=subject,
                status="failed",
                error_message=error_msg
            )
            
            return {
                "success": False,
                "message": f"Failed to send email: {error_msg}"
            }
    
    def _send_email(
        self, 
        recipient: str, 
        subject: str, 
        body: str, 
        attachments: List[str]
    ) -> Dict:
        """Actually send the email via SMTP"""
        
        # Check if we have credentials
        if not self.sender_password:
            logger.warning("Email password not configured. Simulating email send.")
            return {
                "success": True,
                "message": "Email simulated (no credentials configured)",
                "message_id": "simulated"
            }
        
        # Create message
        msg = MIMEMultipart()
        msg["From"] = self.sender_email
        msg["To"] = recipient
        msg["Subject"] = subject
        
        # Add body
        msg.attach(MIMEText(body, "plain"))
        
        # Add attachments
        for attachment_path in attachments:
            if Path(attachment_path).exists():
                with open(attachment_path, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                
                encoders.encode_base64(part)
                
                filename = Path(attachment_path).name
                part.add_header(
                    "Content-Disposition",
                    f"attachment; filename= {filename}"
                )
                
                msg.attach(part)
        
        # Connect to SMTP and send
        try:
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                if self.use_tls:
                    server.starttls()
                
                server.login(self.sender_email, self.sender_password)
                
                text = msg.as_string()
                server.sendmail(self.sender_email, recipient, text)
                
                return {
                    "success": True,
                    "message": "Email sent successfully",
                    "message_id": "sent"
                }
                
        except smtplib.SMTPAuthenticationError:
            return {
                "success": False,
                "message": "SMTP authentication failed. Check your email credentials."
            }
        except smtplib.SMTPException as e:
            return {
                "success": False,
                "message": f"SMTP error: {str(e)}"
            }
        except Exception as e:
            return {
                "success": False,
                "message": f"Unexpected error: {str(e)}"
            }
    
    def _validate_email(self, email: str) -> bool:
        """Validate email address format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def reset_hourly_counter(self):
        """Reset the hourly email counter"""
        self._emails_sent_this_hour = 0
    
    def get_hourly_status(self) -> Dict:
        """Get current hourly email status"""
        return {
            "sent_this_hour": self._emails_sent_this_hour,
            "max_per_hour": self._max_emails_per_hour,
            "remaining": self._max_emails_per_hour - self._emails_sent_this_hour
        }


# Global instance
email_sender = EmailApplicationSender()
