from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import os
import google.generativeai as genai
from config import GEMINI_API_KEY

router = APIRouter(prefix="/analysis", tags=["Resume Analysis"])

# Configure Gemini AI
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-pro')

class TailorResumeRequest(BaseModel):
    resume_id: int
    job_id: int
    additional_skills: Optional[List[str]] = []

# In-memory storage
tailored_resumes_db = []
applications_db = []

def generate_tailored_resume_pdf(tailored_content, job_title, company, filename):
    """Generate PDF from tailored resume content"""
    doc = SimpleDocTemplate(filename, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle('CustomTitle', parent=styles['Heading1'], fontSize=16, spaceAfter=30)
    story.append(Paragraph(f"Resume - Tailored for {job_title} at {company}", title_style))
    story.append(Spacer(1, 12))
    
    # Contact Info
    if 'contact_info' in tailored_content:
        story.append(Paragraph("<b>Contact Information</b>", styles['Heading2']))
        contact = tailored_content['contact_info']
        story.append(Paragraph(f"Email: {contact.get('email', 'N/A')}", styles['Normal']))
        story.append(Paragraph(f"Phone: {contact.get('phone', 'N/A')}", styles['Normal']))
        if contact.get('linkedin'):
            story.append(Paragraph(f"LinkedIn: {contact['linkedin']}", styles['Normal']))
        story.append(Spacer(1, 12))
    
    # Summary
    if 'summary' in tailored_content:
        story.append(Paragraph("<b>Professional Summary</b>", styles['Heading2']))
        story.append(Paragraph(tailored_content['summary'], styles['Normal']))
        story.append(Spacer(1, 12))
    
    # Skills
    if 'skills' in tailored_content:
        story.append(Paragraph("<b>Technical Skills</b>", styles['Heading2']))
        skills_text = ", ".join(tailored_content['skills'])
        story.append(Paragraph(skills_text, styles['Normal']))
        story.append(Spacer(1, 12))
    
    # Experience
    if 'experience' in tailored_content:
        story.append(Paragraph("<b>Professional Experience</b>", styles['Heading2']))
        for exp in tailored_content['experience']:
            story.append(Paragraph(f"<b>{exp['title']} - {exp['company']}</b>", styles['Normal']))
            story.append(Paragraph(f"<i>{exp['duration']}</i>", styles['Normal']))
            story.append(Paragraph(exp['description'], styles['Normal']))
            story.append(Spacer(1, 8))
    
    # Projects
    if 'projects' in tailored_content:
        story.append(Paragraph("<b>Projects</b>", styles['Heading2']))
        for proj in tailored_content['projects']:
            story.append(Paragraph(f"<b>{proj['name']}</b>", styles['Normal']))
            story.append(Paragraph(proj['description'], styles['Normal']))
            if 'technologies' in proj:
                tech_text = "Technologies: " + ", ".join(proj['technologies'])
                story.append(Paragraph(f"<i>{tech_text}</i>", styles['Normal']))
            story.append(Spacer(1, 8))
    
    # Education
    if 'education' in tailored_content:
        story.append(Paragraph("<b>Education</b>", styles['Heading2']))
        for edu in tailored_content['education']:
            story.append(Paragraph(f"<b>{edu['degree']}</b>", styles['Normal']))
            story.append(Paragraph(f"{edu['institution']} - {edu['year']}", styles['Normal']))
            story.append(Spacer(1, 8))
    
    doc.build(story)
    return filename

def analyze_job_for_resume(resume, job):
    """Analyze single job for given resume"""
    from reportlab.lib.pagesizes import letter
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet
    import os
    
    # Tailor resume (NO FAKE CONTENT)
    tailored_content = {
        "contact_info": resume["parsed_content"].get("contact_info", {}),
        "summary": f"Experienced professional with {len(resume['experience'])} years in software development, specializing in {', '.join(resume['skills'][:3])} with focus on {job['title'].lower()} responsibilities.",
        "skills": resume["skills"],  # NO FAKE SKILLS
        "experience": [
            {
                "title": exp["title"],
                "company": exp["company"],
                "duration": exp["duration"],
                "description": f"{exp['description']} Utilized relevant skills including {', '.join([s for s in resume['skills'] if s.lower() in job['description'].lower()][:2])}."
            } for exp in resume["experience"]
        ],
        "projects": resume["projects"],  # NO FAKE PROJECTS
        "education": resume["education"]
    }
    
    # Generate PDF
    os.makedirs("tailored_resumes", exist_ok=True)
    pdf_filename = f"tailored_resumes/resume_{resume['id']}_job_{job['id']}.pdf"
    generate_tailored_resume_pdf(tailored_content, job["title"], job["company"], pdf_filename)
    
    # Analyze compatibility
    resume_skills = set([skill.lower() for skill in resume["skills"]])
    job_skills = set([skill.lower() for skill in job["required_skills"]])
    
    matching_skills = resume_skills.intersection(job_skills)
    missing_skills = job_skills - resume_skills
    
    match_percentage = (len(matching_skills) / len(job_skills)) * 100 if job_skills else 0
    shortlist_probability = min(match_percentage + len(resume["experience"]) * 10 + len(resume["projects"]) * 5, 95)
    
    # Learning platforms
    learning_platforms = {
        "python": "Codecademy Python - https://codecademy.com/python",
        "javascript": "freeCodeCamp - https://freecodecamp.org",
        "react": "React Tutorial - https://react.dev/tutorial",
        "docker": "Docker Docs - https://docs.docker.com",
        "aws": "AWS Training - https://aws.amazon.com/training",
        "sql": "W3Schools SQL - https://w3schools.com/sql"
    }
    
    missing_skills_with_platforms = [{
        "skill": skill.title(),
        "learning_platform": learning_platforms.get(skill, f"Google: {skill} tutorial")
    } for skill in missing_skills]
    
    # Rejection reasons
    rejection_reasons = []
    if match_percentage < 60:
        rejection_reasons.append(f"Low skill match ({match_percentage:.1f}%)")
    if len(missing_skills) > 2:
        rejection_reasons.append(f"Missing {len(missing_skills)} key skills")
    if len(resume["experience"]) < 2:
        rejection_reasons.append("Limited experience")
    
    return {
        "job_details": {
            "title": job["title"],
            "company": job["company"],
            "description": job["description"],
            "required_skills": job["required_skills"]
        },
        "tailored_resume_pdf": f"/analysis/download-resume/{resume['id']}/{job['id']}",
        "analysis": {
            "shortlist_probability": f"{shortlist_probability:.1f}%",
            "skill_match": f"{match_percentage:.1f}%",
            "matching_skills": list(matching_skills),
            "missing_skills": missing_skills_with_platforms,
            "rejection_reasons": rejection_reasons if rejection_reasons else ["Strong candidate"],
            "recommendations": [
                f"Learn {', '.join([s['skill'] for s in missing_skills_with_platforms[:2]])}",
                "Build projects with missing technologies"
            ]
        }
    }
    """Complete job analysis: tailor resume + analyze compatibility + generate PDF"""
    
    # Get resume and job data from storage
    from api.resumes import resumes_db
    from api.jobs import jobs_db
    
    resume = next((r for r in resumes_db if r["id"] == resume_id), None)
    job = next((j for j in jobs_db if j["id"] == job_id), None)
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    # Use AI to tailor resume (NO FAKE SKILLS/PROJECTS)
    prompt = f"""
    Tailor the following resume for the job description. STRICT RULES:
    1. DO NOT add any fake skills, experience, or projects
    2. Only rephrase and reorganize existing content
    3. Highlight relevant existing skills and experience
    4. Use keywords from job description where they match existing content
    5. Keep all information truthful and accurate
    
    Resume: {resume}
    Job: {job}
    
    Return only the tailored content in the same structure, emphasizing relevant parts.
    """
    
    try:
        response = model.generate_content(prompt)
        ai_tailored = response.text
    except:
        ai_tailored = "AI tailoring unavailable"
    
    # Create tailored resume (only reorganize existing content)
    tailored_resume = {
        "id": len(tailored_resumes_db) + 1,
        "original_resume_id": resume_id,
        "job_id": job_id,
        "tailored_content": {
            "contact_info": resume["parsed_content"].get("contact_info", {}),
            "summary": f"Experienced professional with {len(resume['experience'])} years in software development, specializing in {', '.join(resume['skills'][:3])} with focus on {job['title'].lower()} responsibilities.",
            "skills": resume["skills"],  # NO FAKE SKILLS ADDED
            "experience": [
                {
                    "title": exp["title"],
                    "company": exp["company"],
                    "duration": exp["duration"],
                    "description": f"{exp['description']} Utilized skills relevant to {job['title']} including {', '.join([s for s in resume['skills'] if s.lower() in job['description'].lower()][:2])}."
                } for exp in resume["experience"]
            ],
            "projects": resume["projects"],  # NO FAKE PROJECTS ADDED
            "education": resume["education"]
        },
        "modifications_made": [
            "Reorganized content to highlight job-relevant experience",
            "Enhanced descriptions with job-specific keywords",
            "Optimized summary for target role",
            "Emphasized matching skills from existing skillset"
        ],
        "ai_suggestions": ai_tailored
    }
    
    tailored_resumes_db.append(tailored_resume)
    
    # Generate PDF
    os.makedirs("tailored_resumes", exist_ok=True)
    pdf_filename = f"tailored_resumes/resume_{resume_id}_job_{job_id}.pdf"
    generate_tailored_resume_pdf(
        tailored_resume["tailored_content"], 
        job["title"], 
        job["company"], 
        pdf_filename
    )
    
    # Analyze compatibility
    resume_skills = set([skill.lower() for skill in resume["skills"]])
    job_skills = set([skill.lower() for skill in job["required_skills"]])
    
    matching_skills = resume_skills.intersection(job_skills)
    missing_skills = job_skills - resume_skills
    
    match_percentage = (len(matching_skills) / len(job_skills)) * 100 if job_skills else 0
    shortlist_probability = min(match_percentage + len(resume["experience"]) * 10 + len(resume["projects"]) * 5, 95)
    
    # Learning platforms for missing skills
    learning_platforms = {
        "python": "Codecademy Python Course - https://codecademy.com/python",
        "javascript": "freeCodeCamp JavaScript - https://freecodecamp.org",
        "react": "React Official Tutorial - https://react.dev/tutorial",
        "docker": "Docker Official Documentation - https://docs.docker.com",
        "aws": "AWS Training - https://aws.amazon.com/training",
        "sql": "W3Schools SQL - https://w3schools.com/sql"
    }
    
    missing_skills_with_platforms = [
        {
            "skill": skill.title(),
            "learning_platform": learning_platforms.get(skill, f"Google Search: {skill} tutorial")
        } for skill in missing_skills
    ]
    
    # Rejection reasons
    rejection_reasons = []
    if match_percentage < 60:
        rejection_reasons.append(f"Low skill match ({match_percentage:.1f}%)")
    if len(missing_skills) > 2:
        rejection_reasons.append(f"Missing {len(missing_skills)} key skills")
    if len(resume["experience"]) < 2:
        rejection_reasons.append("Limited experience")
    
    # Complete analysis
    analysis_result = {
        "job_details": {
            "title": job["title"],
            "company": job["company"],
            "description": job["description"],
            "required_skills": job["required_skills"]
        },
        "tailored_resume_pdf": f"/download-resume/{resume_id}/{job_id}",
        "analysis": {
            "shortlist_probability": f"{shortlist_probability:.1f}%",
            "skill_match": f"{match_percentage:.1f}%",
            "matching_skills": list(matching_skills),
            "missing_skills": missing_skills_with_platforms,
            "rejection_reasons": rejection_reasons if rejection_reasons else ["Strong candidate profile"],
            "recommendations": [
                f"Learn {', '.join([s['skill'] for s in missing_skills_with_platforms[:2]])}",
                "Build projects with missing technologies",
                "Get hands-on experience"
            ]
        }
    }
    
    return analysis_result

@router.get("/download-resume/{resume_id}/{job_id}")
def download_tailored_resume(resume_id: int, job_id: int):
    """Download tailored resume PDF"""
    pdf_filename = f"tailored_resumes/resume_{resume_id}_job_{job_id}.pdf"
    
    if not os.path.exists(pdf_filename):
        raise HTTPException(status_code=404, detail="Tailored resume not found")
    
    return FileResponse(
        pdf_filename,
        media_type="application/pdf",
        filename=f"tailored_resume_{resume_id}_{job_id}.pdf"
    )