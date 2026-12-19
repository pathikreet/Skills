#!/usr/bin/env python3
"""
Resume Renderer Script
Automates the generation of tailored resumes in Markdown, HTML, and LaTeX
by combining a JSON profile file with the provided templates under resources/templates.
"""

import os
import json
import sys
from pathlib import Path

# Paths
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
TEMPLATES_DIR = SKILL_DIR / "resources" / "templates"

def load_json(filepath):
    """Loads a JSON file safely."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {filepath}: {e}")
        sys.exit(1)

def replace_placeholders(content, data):
    """
    Replaces bracketed placeholders like [YOUR NAME] with values from data dict.
    Also handles lists (like core skills and bullet points).
    """
    # Simple replacement dictionary
    replacements = {
        "[YOUR NAME]": data.get("name", "[YOUR NAME]"),
        "[City, State, Zip]": data.get("location", "[City, State, Zip]"),
        "[Phone Number]": data.get("phone", "[Phone Number]"),
        "[Email Address]": data.get("email", "[Email Address]"),
        "[LinkedIn Profile URL]": data.get("linkedin", "[LinkedIn Profile URL]"),
        "[LinkedIn Profile]": data.get("linkedin_username", "[LinkedIn Profile]"),
        "[GitHub/Portfolio URL]": data.get("github", "[GitHub/Portfolio URL]"),
        "[GitHub/Portfolio Link]": data.get("github", "[GitHub/Portfolio Link]"),
        "[GitHub Username]": data.get("github_username", "[GitHub Username]"),
        "[Target Role Title]": data.get("target_role", "[Target Role Title]"),
        "[YOE]": str(data.get("years_of_experience", "[YOE]")),
    }
    
    # Map core competencies if provided
    competencies = data.get("core_competencies", [])
    for i in range(1, 4):
        placeholder = f"[Core Competency {i}]"
        val = competencies[i-1] if i-1 < len(competencies) else f"[Core Competency {i}]"
        replacements[placeholder] = val

    # Perform direct string replacements for header & summary
    for placeholder, val in replacements.items():
        content = content.replace(placeholder, val)
        
    # Replace skills categories
    skills = data.get("skills", {})
    skill_keys = {
        "Languages": "[e.g., Python, JavaScript, TypeScript, SQL, HTML/CSS]",
        "Frameworks & Libraries": "[e.g., React, Next.js, Node.js, FastAPI, Flask, Pandas]",
        "Databases & Caching": "[e.g., PostgreSQL, SQLite, MongoDB, Redis]",
        "Tools & DevOps": "[e.g., Git, Docker, AWS (S3, EC2), GitHub Actions, CI/CD]",
        "Methodologies": "[e.g., Agile/Scrum, Test-Driven Development (TDD), RESTful API Design]"
    }
    for key, placeholder in skill_keys.items():
        if key in skills:
            skills_str = ", ".join(skills[key])
            content = content.replace(placeholder, skills_str)
    
    return content

def main():
    profile_path = SKILL_DIR / "profile_sample.json"
    if not profile_path.exists():
        # Create a sample profile JSON if it doesn't exist
        sample_profile = {
            "name": "Jane Doe",
            "location": "San Francisco, CA 94105",
            "phone": "+1 (555) 019-2834",
            "email": "jane.doe@example.com",
            "linkedin": "https://linkedin.com/in/janedoe",
            "linkedin_username": "janedoe",
            "github": "https://github.com/janedoe",
            "github_username": "janedoe",
            "target_role": "Senior Software Engineer",
            "years_of_experience": 6,
            "core_competencies": [
                "Distributed Systems Architecture",
                "Cloud Native Development",
                "High-Performance APIs"
            ],
            "skills": {
                "Languages": ["Python", "Go", "TypeScript", "SQL", "HTML/CSS"],
                "Frameworks & Libraries": ["FastAPI", "React", "Next.js", "gRPC", "Pytest"],
                "Databases & Caching": ["PostgreSQL", "Redis", "Elasticsearch"],
                "Tools & DevOps": ["Docker", "Kubernetes", "AWS (EKS, S3, RDS)", "GitHub Actions", "Git"],
                "Methodologies": ["Microservices Design", "CI/CD", "Test-Driven Development (TDD)", "Agile/Scrum"]
            }
        }
        with open(profile_path, 'w', encoding='utf-8') as f:
            json.dump(sample_profile, f, indent=4)
        print(f"Created sample profile at {profile_path}")

    # Load profile data
    data = load_json(profile_path)
    print(f"Rendering resume templates for {data.get('name')}...")

    # Render each template
    output_dir = SKILL_DIR / "output"
    output_dir.mkdir(exist_ok=True)

    templates = {
        "markdown_template.md": "resume.md",
        "html_template.html": "resume.html",
        "latex_template.tex": "resume.tex"
    }

    for t_name, o_name in templates.items():
        t_path = TEMPLATES_DIR / t_name
        o_path = output_dir / o_name

        if not t_path.exists():
            print(f"Warning: Template {t_name} not found at {t_path}")
            continue

        with open(t_path, 'r', encoding='utf-8') as f:
            content = f.read()

        rendered = replace_placeholders(content, data)

        with open(o_path, 'w', encoding='utf-8') as f:
            f.write(rendered)
        print(f"Successfully rendered: {o_path}")

    print("\nResume generation complete! Output files are available in the 'output' directory.")
    print("Feel free to edit 'profile_sample.json' and run this script again.")

if __name__ == "__main__":
    main()
