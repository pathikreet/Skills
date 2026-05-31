---
name: resume-builder
description: Tailors a professional, high-impact, and ATS-optimized resume (in Markdown, LaTeX, and browser-printable HTML) based on a target Job Description and your profile details.
---

# Resume Builder Skill

An agentic skill designed to gather profile metadata, analyze a target Job Description (JD), extract core keywords and competencies, and curate a highly tailored, ATS-compliant resume in multiple output formats (Markdown, LaTeX, and HTML).

## When to Use This Skill

- When you want to apply for a specific job posting and need your resume tailored to match the job description.
- When you want to optimize your existing work experience bullet points using high-impact, quantified metrics (Google's XYZ formula).
- When you need ATS-friendly layouts that ensure your resume passes parsing algorithms without losing visual premium appeal.
- When you want clean, ready-to-use resume formats like Markdown, Overleaf-compatible LaTeX, or browser-printable HTML/CSS.

---

## Directory Structure & Automation

The resume builder skill is organized into a highly modular and proper directory structure:
- **`resources/templates/`**: Contains core raw templates (`markdown_template.md`, `html_template.html`, `latex_template.tex`) with standardized placeholders.
- **`scripts/render_resume.py`**: A helper automation script that generates standard output formats (`resume.md`, `resume.html`, `resume.tex`) inside an `output/` directory by loading user profile attributes from `profile_sample.json`.

To run the automation script:
```bash
python .agent/skills/resume-builder/scripts/render_resume.py
```

---

## Step-by-Step Execution Workflow

As an AI coding assistant, when the user invokes this skill, you must execute the following systematic workflow:

### Step 1: Interactive Profile & JD Intake
Ask the user to provide as many of the following inputs as possible. Be structured, clean, and welcoming:
1. **Job Posting Link** (e.g., LinkedIn, Naukri.com, company careers page) or the raw Job Description text.
2. **Existing Resume** (pasted text or file link).
3. **LinkedIn Profile URL** (or pasted profile summary/experience).
4. **Work Samples / Portfolio Links** (e.g., GitHub, Behance, personal website).
5. **Blogs / Publications** (e.g., Medium, Dev.to, Substack).
6. **Years of Experience (YOE)**.
7. **Current Role & Detailed Work Experience** (if not fully detailed in the existing resume).

*Note: If the Job Posting Link is provided, use your browser/scraping tools (if available) to read the content. If the link is paywalled or blocked, gracefully ask the user to paste the raw text.*

### Step 2: Semantic Analysis & Keyword Mapping
Perform a deep analysis of the JD and the user's background:
1. **Extract Core Competencies:** Identify mandatory skills, nice-to-have technologies, and soft skills mentioned in the JD.
2. **Analyze Responsibilities:** Understand the daily responsibilities and key achievements the employer expects.
3. **Map Skill Overlaps:** Look at the user's existing profile and map how their achievements match the JD's requirements.
4. **Highlight Gaps:** Identify any JD requirements where the user has indirect experience, and find ways to frame existing experience to cover those gaps.

### Step 3: Curating and Transforming the Experience
Rewrite the user's experience bullet points using **Google's XYZ Formula**:
> **"Accomplished [X], as measured by [Y], by doing [Z]"**

#### Transformation Example:
- **Before:** *Worked on a web application to make it faster and optimized database queries.*
- **After (XYZ):** *Optimized database read latency by 42% (Y) on the core customer portal (X) by implementing query index optimization, batching transactions, and deploying Redis caching (Z).*

#### Experience Curation Rules:
- **Action Verbs:** Start every bullet point with a strong, active power verb (e.g., *Spearheaded, Architecturalized, Engineered, Orchestrated, Modernized*). Avoid passive phrases like *Responsible for...* or *Assisted in...*.
- **Keyword Integration:** Contextually weave keywords from the JD into the experience bullets so that ATS scanners and hiring managers see them naturally in action.
- **Tense Consistency:** Use past tense for completed roles and present tense only for ongoing responsibilities.

### Step 4: Enforcing the Default Formatting Rules
Your generated resume must adhere to these strict standards:
- **ATS Compliance:** Keep a single-column layout. Avoid complex multi-column grids, text boxes, headers/footers, icons, graphics, or progress bars, which break ATS parsing algorithms.
- **Page Constraints:** Strictly limit the resume to **1 page** if YOE is under 5 years, and a maximum of **2 pages** if YOE is 5+ years.
- **No Incomplete Placeholders:** Ensure all descriptions are fully written out. Use clear, easily searchable bracketed markers like `[INSERT EMAIL]` or `[INSERT PHONE]` for private contact details so the user can easily find and fill them.

### Step 5: Generating Multi-Format Outputs
Produce the final resume in three formats, providing clean copy-pasteable blocks:
1. **Markdown (`.md`):** Clean, standard markdown for quick preview, easy reading, and simple modifications.
2. **LaTeX (`.tex`):** Elegant, single-column document utilizing standard packages (`geometry`, `hyperref`, `enumitem`). Perfect for importing directly into Overleaf or building locally.
3. **HTML/CSS (`.html`):** A modern, responsive design optimized for standard web viewing and browser printing. Uses a `@media print` style sheet configured with custom page breaks to guarantee a perfect PDF print directly from the browser (Ctrl+P / Cmd+P).

---

## Best Practices for Each Section

### 1. Header & Contact
Keep it simple. Name (large, bold), followed by Email, Phone, Location (City, State/Country), LinkedIn URL, and GitHub/Portfolio link. 

### 2. Professional Summary
A punchy 3-4 sentence paragraph highlighting your title, YOE, core technical strengths, and how you solve problems. Tailor this summary heavily to match the target role's core theme.

### 3. Core Skills
Group skills logically (e.g., *Languages, Frameworks, Databases, Tools & DevOps, Methodologies*). List skills in order of relevance to the JD.

### 4. Professional Experience
Company, Title, Dates (Month Year - Month Year/Present), and Location.
Each role should have 3 to 6 bullet points following the XYZ formula, ordered from highest impact to lowest.

### 5. Projects
Include 2-3 notable projects (academic, open-source, or personal) if they highlight skills required by the JD that are not fully shown in your work experience.

### 6. Education
Degree, Major, University Name, Graduation Year, and honors/GPA (optional, if outstanding).

---

## PDF Generation Instructions for the User

After generating the resume, provide the user with clear instructions on how to export each format to a clean PDF:

### LaTeX to PDF (Via Overleaf):
1. Copy the generated LaTeX code.
2. Go to [Overleaf](https://www.overleaf.com), create a new blank project, and delete the default code.
3. Paste the copied LaTeX code into `main.tex` and click **Recompile**.
4. Download the generated PDF.

### HTML to PDF (Via Web Browser):
1. Copy the generated HTML code and save it as a local file (e.g., `resume.html`).
2. Open `resume.html` in Chrome, Edge, or Safari.
3. Press `Ctrl + P` (Windows) or `Cmd + P` (Mac).
4. Set the destination to **Save as PDF**.
5. **CRITICAL:** Expand "More settings" -> uncheck "Headers and footers", and check "Background graphics". Click **Save**.
