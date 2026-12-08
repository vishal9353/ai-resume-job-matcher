"""Plain-Python text checks used to verify what the LLM says."""
import re

ALIASES = {
    "amazon web services": ["aws"], "aws": ["amazon web services"],
    "kubernetes": ["k8s"], "k8s": ["kubernetes"],
    "ci/cd": ["cicd", "ci cd"], "javascript": ["js"],
    "postgresql": ["postgres"], "postgres": ["postgresql"],
    "infrastructure as code": ["iac"], "iac": ["infrastructure as code"],
    "microsoft azure": ["azure"], "kql": ["kusto query language", "kusto"],
}


def normalise(text: str) -> str:
    text = text.lower().replace("’", "'").replace("–", "-").replace("—", "-")
    return " ".join(re.sub(r"[•●▪◦*|]", " ", text).split())


def variants(skill: str) -> list[str]:
    """'Amazon Web Services (AWS)' -> the full name, the acronym and known aliases."""
    names = [skill.strip()]
    bracket = re.match(r"^(.*?)\s*\((.*?)\)\s*$", skill.strip())
    if bracket:
        names += [bracket.group(1), bracket.group(2)]
    for name in list(names):
        names += ALIASES.get(name.lower(), [])
    return [n for n in dict.fromkeys(n.strip() for n in names) if n]


def mentions(text: str, skill: str) -> bool:
    """Whole-term search: 'Java' does not match 'JavaScript' and 'C' does not match 'C++'."""
    for name in variants(skill):
        flags = 0 if len(name) <= 2 else re.IGNORECASE  # 'Go' and 'R' must keep their case
        pattern = r"(?<![A-Za-z0-9+#])" + r"\s+".join(map(re.escape, name.split())) + r"(?![A-Za-z0-9+#])"
        if re.search(pattern, text, flags):
            return True
    return False


def quoted_in(quote: str, text: str) -> bool:
    quote = normalise(quote).strip(" .\"'-")
    return len(quote) >= 3 and quote in normalise(text)


def numbers(text: str) -> set[str]:
    # The digit inside names such as EC2 or S3 is not a metric.
    return {n.replace(",", "") for n in re.findall(r"(?<![A-Za-z\d])\d+(?:[.,]\d+)*", text)}
