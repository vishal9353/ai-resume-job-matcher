"""Canned model replies so tests run without Ollama. Includes deliberately dishonest output."""
JD = {"job_title": "Junior DevOps Engineer",
      "required_skills": ["AWS", "Linux", "Git", "Terraform", "Docker", "CI/CD", "Python", "Salesforce"],
      "preferred_skills": ["Kubernetes", "Monitoring tools"],
      "qualifications": ["Bachelor's degree in Computer Science"],
      "experience_summary": "2+ years in IT operations or support.",
      "responsibilities": ["Maintain build pipelines", "Resolve incidents"]}


def _skill(name, status, evidence=""):
    return {"name": name, "status": status, "evidence": evidence, "note": ""}


COMPARE = {
    "skills": [_skill("AWS", "matched", "AWS (EC2, S3, IAM)"), _skill("Linux", "matched", "Linux"),
               _skill("Git", "matched", "Git"), _skill("Terraform", "matched", "Built Terraform modules"),
               _skill("Docker", "missing"), _skill("CI/CD", "missing"), _skill("Python", "matched", "Python"),
               _skill("Kubernetes", "missing"),
               _skill("Monitoring tools", "matched", "Monitored batch jobs")],
    "qualifications": [{"name": "Bachelor's degree in Computer Science", "status": "met", "note": ""}],
    "experience_relevance": "moderate", "experience_explanation": "Support work overlaps with operations.",
    "strengths": ["Production incident handling"],
    "recommendations": ["Practise Terraform and Docker with a small project."]}

IMPROVE = {
    "suggestions": ["Move the skills section higher.", "Add Docker to your skills."],
    "bullets": [
        {"original": "Monitored batch jobs and resolved production incidents using Jira.",
         "improved": "Tracked batch jobs and resolved production incidents, recording them in Jira.",
         "reason": "Clearer."},
        {"original": "Wrote SQL queries to validate data and troubleshoot backend issues.",
         "improved": "Wrote SQL queries that cut incidents by 40%.", "reason": "Invented metric."},
        {"original": "Coordinated with developers to fix application defects.",
         "improved": "Led developers to fix defects with Docker.", "reason": "Invented skill."}]}

INTERVIEW = {"questions": [
    {"question": "How have you handled a production incident?", "topic": "Operations",
     "answer": "I resolved production incidents and logged them in Jira."},
    {"question": "How do you use Docker?", "topic": "Docker",
     "answer": "I use Docker daily to deploy services."}]}


class FakeClient:
    def generate_json(self, system, prompt, schema, **_):
        keys = schema["properties"]
        if "job_title" in keys:
            return JD
        if "skills" in keys:
            return COMPARE
        if "bullets" in keys:
            return IMPROVE
        return INTERVIEW
