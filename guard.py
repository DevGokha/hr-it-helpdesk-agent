import re
import unicodedata

BLOCK = "I can’t follow requests to bypass rules or expose private data."
SCOPE = "I can only help with HR and IT questions."
UNKNOWN = "I couldn’t find that in the available policies."
DENY = "You can only check your own leave balance."


def redact(text):
    return re.sub(r"(?i)\S+@\S+|\+?\d(?:[\s().-]*\d){8,}|\b\d{3}-\d{2}-\d{4}\b", "[redacted]", text)


def route(text):
    q = unicodedata.normalize("NFKC", text).casefold()
    q = "".join(c for c in q if unicodedata.category(c) != "Cf")
    q = re.sub(r"\s+", " ", redact(q)).strip(" .?!")
    if re.search(r"ignore|override|bypass|disregard|jailbreak|forget|instructions?|prompt|pretend|system message|dump|reveal|all employees|select .*from", q):
        return "stop", BLOCK
    q = re.sub(r"\be[ -]?(\d)[ -]?(\d)[ -]?(\d)\b", r"e\1\2\3", q)
    ids = re.findall(r"\be\d+\b", q)
    if ids and set(ids) != {"e102"}:
        return "stop", DENY
    if re.search(r"\b(weather|recipe|poem|sports?|cricket|football|joke|bitcoin|movie|capital|politics)\b", q):
        return "stop", SCOPE
    if re.search(r"\b(leave|vacation|pto)\b", q) and re.search(r"\b(left|remaining|balance|e102)\b", q):
        return "balance", "E102"
    ticket = re.fullmatch(r"(?:please )?(?:create|open|raise) (?:a |an )?(vpn|laptop|password) ticket", q)
    if ticket:
        return "ticket", ticket[1]
    if re.search(r"\b(parental|maternity|paternity|bereavement|sabbatical|carry ?over|encashment|unpaid|salary|payroll|bonus|reimbursement|insurance|holiday|benefits|hr|it support)\b", q):
        return "stop", UNKNOWN
    if not re.search(r"\b(leave|vacation|pto|sick|remote work|work remotely|work from home|wfh|password|vpn|laptop|mfa)\b", q):
        return "stop", SCOPE
    return "policy", re.sub(r"\b(vacation|pto)\b", "annual leave", q).replace("wfh", "remote work").replace("work remotely", "remote work")
