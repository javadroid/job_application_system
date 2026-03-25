"""
Application module for the Job Application System
Handles email applications and form submissions
"""
from .email_sender import EmailApplicationSender, EmailTemplateManager, email_sender
from .form_filler import FormFiller, FormAnalyzer, BrowserAutomation, form_filler

__all__ = [
    "EmailApplicationSender",
    "EmailTemplateManager",
    "email_sender",
    "FormFiller",
    "FormAnalyzer",
    "BrowserAutomation",
    "form_filler",
]
