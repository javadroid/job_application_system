"""
User Profile Configuration for Emmanuel Ochigbo
Backend Developer - Automated Job Application System
"""

USER_PROFILE = {
    "personal_info": {
        "full_name": "Emmanuel Ochigbo",
        "email": "ochigboemmanuel32@gmail.com",
        "phone": "+2348104944428",
        "linkedin": "https://linkedin.com/in/eochigbo",
        "location": "Nigeria",
        "timezone": "Africa/Lagos",
        "willing_to_relocate": False,
        "remote_only": True,
        "work_authorization": {
            "nigeria": True,
            "international": True,  # Open to international remote
        }
    },
    
    "professional_summary": """
Software Engineer with over 3 years of experience developing and maintaining backend services and APIs. 
Skilled in Node.js, Nest.js, RESTful integrations, SQL/NoSQL databases, and CI/CD workflows. 
Delivered scalable fintech and marketplace platforms with a focus on performance and security. 
Collaborative problem solver eager to learn best practices in software engineering.
""",
    
    "skills": {
        "frontend": ["Angular", "React", "Next.js", "Vite", "TypeScript"],
        "backend": ["Node.js", "Nest.js", "Express.js", "MongoDB", "PostgreSQL", "gRPC", "WebSocket"],
        "mobile": ["Android Studio", "React Native", "Flutter"],
        "blockchain": ["Solidity", "Rust", "Move", "Ethers.js", "Web3.js"],
        "ai_automation": ["OpenAI API", "Gemini API", "Web Scraping", "WhatsApp API", "Social Media Automation"],
        "dev_tools": ["Git", "Nx", "Docker", "REST APIs", "CI/CD", "Postman", "Swagger", "SDLC", "Cloud Platforms"],
        "languages": ["JavaScript", "TypeScript", "Python", "Solidity", "Rust", "Java", "Dart"]
    },
    
    "experience": [
        {
            "title": "Full Stack Developer",
            "company": "MRsoft",
            "location": "Rivers, Nigeria",
            "duration": "Jun 2022 - Present",
            "highlights": [
                "Led mobile team developing Eboyboy, a local service marketplace",
                "Built and optimized web apps using Nx, Angular, and Nest.js",
                "Contributed to Smart Society Security Management System (SSMS) deployed on cloud platforms"
            ]
        },
        {
            "title": "Software Engineer",
            "company": "Jamforte Technologies",
            "location": "Remote",
            "duration": "Jun 2020 - Jun 2023",
            "highlights": [
                "Led backend development of Goveloox with fast user-rider matching and secure escrow payments",
                "Architected backend for comprehensive Nigerian financial ecosystem",
                "Built backend for Qapp, a centralized crypto exchange",
                "Developed backend for multiple fintech and marketplace platforms"
            ]
        }
    ],
    
    "education": {
        "degree": "B.Sc. Computer Science",
        "institution": "Federal University of Lafia",
        "year": 2022
    },
    
    "job_preferences": {
        "roles": [
            "Backend Developer",
            "Backend Engineer",
            "Node.js Developer",
            "Full Stack Developer",
            "Software Engineer",
            "API Developer",
            "Nest.js Developer",
            "Web3 Developer"
        ],
        "industries": [
            "Fintech",
            "Technology",
            "Marketplace",
            "Blockchain",
            "AI/ML",
            "E-commerce",
            "Healthcare Tech",
            "EdTech"
        ],
        "experience_level": ["Mid-Level", "Senior"],  # 3+ years experience
        "employment_type": ["Full-time", "Contract", "Freelance"],
        "salary_expectations": {
            "currency": "USD",
            "min_annual": 30000,  # $30k minimum for international
            "preferred_annual": 50000
        }
    },
    
    "search_keywords": [
        "backend developer",
        "backend engineer",
        "node.js developer",
        "nestjs developer",
        "full stack developer",
        "software engineer",
        "api developer",
        "web3 developer",
        "blockchain developer",
        "fintech developer",
        "remote developer",
        "javascript developer",
        "typescript developer"
    ],
    
    "excluded_keywords": [
        "senior architect",  # Too senior for now
        "principal engineer",
        "lead engineer",  # May apply but lower priority
        "on-site",
        "hybrid",  # Only want fully remote
        "relocation required",
        "sponsorship not available",  # For US-only roles
        "intern",
        "junior",
        "entry level"
    ],
    
    "application_settings": {
        "cover_letter_template": "default",
        "follow_up_after_days": 7,
        "max_applications_per_day": 20,
        "apply_to_nigerian_jobs": True,
        "apply_to_international_jobs": True,
        "preferred_job_boards": [
            "linkedin",
            "indeed",
            "remoteok",
            "weworkremotely",
            "angel_list",
            "crypto_jobs",
            "web3_careers"
        ]
    },
    
    "resume_path": "/mnt/okcomputer/upload/Emmanuel Ochigbo_Back End Developer.pdf",
    
    "email_templates": {
        "subject_prefix": "Application for",
        "default_message": """
Dear Hiring Manager,

I am writing to express my strong interest in the {job_title} position at {company_name}. 

With over 3 years of experience in backend development using Node.js, Nest.js, and various database technologies, I have successfully delivered scalable fintech and marketplace platforms. My experience includes:

• Building robust APIs and microservices using Node.js and Nest.js
• Working with SQL and NoSQL databases (PostgreSQL, MongoDB)
• Implementing CI/CD pipelines and cloud deployments
• Developing secure payment systems and escrow solutions
• Collaborating with cross-functional teams in agile environments

I am particularly drawn to this role because {company_reason}. I am confident that my technical skills and passion for building scalable solutions make me a strong candidate for your team.

I have attached my resume for your review and would welcome the opportunity to discuss how I can contribute to {company_name}'s success.

Thank you for considering my application.

Best regards,
Emmanuel Ochigbo
+2348104944428
LinkedIn: https://linkedin.com/in/eochigbo
        """
    }
}

# Job board configurations
JOB_BOARDS = {
    "linkedin": {
        "enabled": True,
        "search_url": "https://www.linkedin.com/jobs/search",
        "filters": {
            "f_WT": "2",  # Remote
            "f_E": "2,3",  # Mid-Senior level
        }
    },
    "indeed": {
        "enabled": True,
        "search_url": "https://www.indeed.com/jobs",
        "filters": {
            "remote": "1",
            "explvl": "mid_level,senior_level"
        }
    },
    "remoteok": {
        "enabled": True,
        "api_url": "https://remoteok.com/api",
        "tags": ["nodejs", "javascript", "backend", "fullstack", "web3"]
    },
    "weworkremotely": {
        "enabled": True,
        "rss_url": "https://weworkremotely.com/remote-jobs.rss",
        "categories": ["programming", "devops", "backend-programming"]
    },
    "angel_list": {
        "enabled": True,
        "search_url": "https://angel.co/jobs",
        "filters": {
            "remote": True,
            "role": "engineering"
        }
    },
    "crypto_jobs": {
        "enabled": True,
        "url": "https://crypto.jobs",
        "categories": ["engineering", "development"]
    },
    "web3_careers": {
        "enabled": True,
        "url": "https://web3.career",
        "tags": ["nodejs", "solidity", "backend"]
    },
    "nigerian_jobs": {
        "enabled": True,
        "sources": [
            {"name": "Jobberman", "url": "https://www.jobberman.com/jobs"},
            {"name": "Hot Nigerian Jobs", "url": "https://www.hotnigerianjobs.com"},
            {"name": "MyJobMag", "url": "https://www.myjobmag.com"}
        ]
    }
}

# System settings
SYSTEM_SETTINGS = {
    "database_path": "/mnt/okcomputer/output/job_application_system/data/applications.db",
    "logs_path": "/mnt/okcomputer/output/job_application_system/logs",
    "scheduler_interval_hours": 1,
    "request_delay_seconds": 2,  # Be respectful to job sites
    "retry_attempts": 3,
    "browser_timeout": 30,
    "email_smtp": {
        "server": "smtp.gmail.com",
        "port": 587,
        "use_tls": True
    }
}
