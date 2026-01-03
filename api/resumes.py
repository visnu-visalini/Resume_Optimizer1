from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Dict, Any

router = APIRouter(prefix="/resumes", tags=["Resumes"])

class SimpleResumeInput(BaseModel):
    skills: List[str]
    experience: str  # Simple text description
    projects: str    # Simple text description

@router.post("/analyze-all")
def create_and_analyze_all(resume_input: SimpleResumeInput):
    """Create resume and analyze against all jobs automatically"""
    
    # Create resume from simple input
    resume_data = {
        "id": 1,
        "skills": resume_input.skills,
        "experience_text": resume_input.experience,
        "projects_text": resume_input.projects,
        "parsed_content": {"contact_info": {}}
    }
    
    # Auto-generate job listings
    jobs = [
        {
            "id": 1,
            "title": "Python Developer",
            "company": "Tech Corp",
            "description": "Looking for Python developer with Django, Flask, REST APIs, and database experience.",
            "required_skills": ["python", "django", "flask", "sql", "rest api"]
        },
        {
            "id": 2,
            "title": "Full Stack Developer",
            "company": "Innovation Inc",
            "description": "Full-stack developer needed with React, Node.js, MongoDB, and cloud experience.",
            "required_skills": ["javascript", "react", "node.js", "mongodb", "aws"]
        },
        {
            "id": 3,
            "title": "DevOps Engineer",
            "company": "Cloud Solutions",
            "description": "DevOps engineer with Docker, Kubernetes, AWS, and CI/CD pipeline experience.",
            "required_skills": ["docker", "kubernetes", "aws", "jenkins", "python"]
        }
    ]
    
    # Analyze each job
    results = []
    
    for job in jobs:
        # Calculate skill match
        resume_skills = set([skill.lower() for skill in resume_input.skills])
        job_skills = set([skill.lower() for skill in job["required_skills"]])
        
        matching_skills = resume_skills.intersection(job_skills)
        missing_skills = job_skills - resume_skills
        
        match_percentage = (len(matching_skills) / len(job_skills)) * 100 if job_skills else 0
        shortlist_probability = min(match_percentage + 20, 95)  # Base boost
        
        # Tailor resume for this job
        tailored_resume = {
            "summary": f"Experienced developer specializing in {', '.join(list(matching_skills)[:3])} with focus on {job['title'].lower()} responsibilities.",
            "skills": resume_input.skills,  # NO FAKE SKILLS
            "experience": f"{resume_input.experience} Relevant experience includes working with {', '.join(list(matching_skills)[:2])}.",
            "projects": f"{resume_input.projects} Projects demonstrate expertise in {', '.join(list(matching_skills)[:2])}."
        }
        
        # Learning platforms for missing skills
        learning_platforms = {
            "python": "Codecademy Python",
            "javascript": "freeCodeCamp",
            "react": "React.dev Tutorial",
            "docker": "Docker Documentation",
            "aws": "AWS Training",
            "sql": "W3Schools SQL"
        }
        
        missing_with_platforms = [{
            "skill": skill.title(),
            "platform": learning_platforms.get(skill, f"Google: {skill} tutorial")
        } for skill in missing_skills]
        
        # Rejection reasons
        rejection_reasons = []
        if match_percentage < 50:
            rejection_reasons.append(f"Low skill match ({match_percentage:.1f}%)")
        if len(missing_skills) > 3:
            rejection_reasons.append(f"Missing {len(missing_skills)} key skills")
        
        if not rejection_reasons:
            rejection_reasons = ["Strong candidate profile"]
        
        # Complete result for this job
        job_result = {
            "job_title": job["title"],
            "company": job["company"],
            "job_description": job["description"],
            "tailored_resume": tailored_resume,
            "analysis": {
                "shortlist_probability": f"{shortlist_probability:.1f}%",
                "skill_match_percentage": f"{match_percentage:.1f}%",
                "matching_skills": list(matching_skills),
                "missing_skills": missing_with_platforms,
                "rejection_reasons": rejection_reasons,
                "recommendations": [
                    f"Learn {', '.join([s['skill'] for s in missing_with_platforms[:2]])}",
                    "Build projects with missing technologies"
                ]
            }
        }
        
        results.append(job_result)
    
    # Return everything
    return {
        "user_input": {
            "skills": resume_input.skills,
            "experience": resume_input.experience,
            "projects": resume_input.projects
        },
        "total_jobs_analyzed": len(jobs),
        "job_analyses": results,
        "summary": {
            "best_match": max(results, key=lambda x: float(x["analysis"]["shortlist_probability"].replace("%", ""))),
            "average_probability": sum(float(r["analysis"]["shortlist_probability"].replace("%", "")) for r in results) / len(results)
        }
    }