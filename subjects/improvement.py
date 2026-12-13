"""Learning Improvement Engine — the optimiser that runs *after* a diagnostic.

The diagnostic assistant (one per subject) finds the **root cause** of a
student's difficulty.  This engine answers the next question: *what exactly
should the student do about it?*  It is deliberately a separate, single
implementation for every subject — the diagnostic brain stays untouched.

Design (three layers, per the project brief):

1. **Curriculum graph** — the subject registry's outline (chapters, lessons and
   the book-derived key concepts) is handed to the planner so every action can
   name a real book and a real lesson instead of an invented topic.
2. **Diagnostic profile** — the finished report's findings, with their evidence
   and confidence, are the only source of "what is weak".
3. **Recommendation** — the model turns (1) and (2) into a minimal, granular,
   measurable remediation plan.

Hard rules the prompt enforces (they are the reason this file exists):

* Granular, never broad.  "Read the chapter again" is a rejected answer; the
  plan must name the exact micro-skill and a concrete action.
* Root cause first.  If the evidence points at a prerequisite, repair that
  prerequisite — but only one the target sub-skill actually needs.
* Book-grounded.  Every target names a book and a lesson from the outline.
* Measurable.  Each target carries a self-check the student can run alone.
* No answer leak.  The student never receives the correct answers of the exam
  they just failed; the plan teaches the method and prescribes *new* practice.
* Persian output, English JSON keys.
"""
from __future__ import annotations

from . import common

# Per-subject remediation playbook.  Kept in one place so the engine stays a
# single implementation; each entry says how a *fix* looks in that subject, as
# opposed to how a *question* looks (that lives in the subject's prompts.py).
SUBJECT_GUIDES = {
    "math": (
        "Remediation in mathematics is a corrected *procedure*, not a reread. "
        "Name the exact operation that breaks (e.g. sign handling while expanding "
        "a product, squaring both sides without checking extraneous roots), show "
        "the corrected step once, then prescribe 3-5 new items that isolate that "
        "single step before returning to full problems."
    ),
    "fizik": (
        "Physics remediation is a corrected *setup*: the chosen relation, the "
        "units, and the limiting case. Have the student write the given/unknown "
        "list and the relation before any algebra, then check the answer's unit "
        "and order of magnitude. Prescribe problems that differ only in the "
        "physical situation, not in the mathematics."
    ),
    "shimi": (
        "Chemistry remediation is a corrected *mapping*: which species reacts "
        "with which, and in what ratio. Require a balanced equation and explicit "
        "unit tracking before any calculation, then 3 new items that change only "
        "the quantity asked for."
    ),
    "zist": (
        "Biology remediation is a corrected *mechanism chain*: cause -> process -> "
        "effect. Have the student redraw the chain in their own words and name the "
        "step where their answer broke, then apply the chain to one new example "
        "(a different organism or condition)."
    ),
    "adabiat": (
        "Literature remediation is a corrected *reading procedure*: locate the "
        "device or the metrical pattern in the text, name the evidence, then state "
        "the effect. Prescribe one new couplet or paragraph of the same kind. "
        "Never send the student to literary-history material: those lessons are "
        "excluded from this assistant."
    ),
    "farsi": (
        "Persian remediation stays inside the lesson's «کارگاه متن‌پژوهی». The fix "
        "is a corrected answer to one of the workshop's three domains (زبانی، "
        "ادبی، فکری): the student rewrites the answer with the textual evidence, "
        "then attempts a *new* workshop-style item on the same lesson. Never "
        "prescribe the exam item itself and never reveal its correct answer."
    ),
    "arabic": (
        "Arabic remediation is a corrected *translation or parsing step* limited to "
        "the structures the book actually teaches. Use the book's own examples, "
        "have the student mark the عامل/علامت اعراب, then translate 3 new short "
        "sentences that contain only the taught groups."
    ),
    "dini": (
        "Religious-studies remediation is a corrected *conceptual distinction* "
        "backed by the lesson's own verse or hadith. Have the student state the "
        "distinction in one sentence, cite the textual evidence, then apply it to "
        "one new situation. Do not ask for translation of the opening verses."
    ),
    "tarikh": (
        "History remediation is a corrected *causal chain with dates*: cause -> "
        "event -> consequence. Have the student rebuild the chain on paper and "
        "place the key dates, then explain one counterfactual. Stay out of "
        "«بیشتر بدانید» and «برگی از تاریخ» material."
    ),
    "joghrafia": (
        "Geography remediation is a corrected *concept-to-example link*: the "
        "definition, one concrete Iranian or world example, and the reading of the "
        "map/graph that shows it. Prescribe one new map or table to read. Stay out "
        "of «بیشتر بدانیم» and «برای مطالعه»."
    ),
    "jameeshenasi": (
        "Sociology remediation is a corrected *definition plus application*: the "
        "student states the concept precisely, distinguishes it from the nearest "
        "similar concept, then applies it to one Iranian social example."
    ),
    "falsafeh": (
        "Philosophy/logic remediation is a corrected *distinction or argument "
        "reconstruction*: premises, inference, conclusion. Have the student "
        "restate the argument in standard form and name the exact step that broke. "
        "For logic, stay out of the footnotes and the حکایت boxes."
    ),
    "eghtesad": (
        "Economics remediation is a corrected *application*: the book avoids direct "
        "definitions, so the student must explain the concept through a small "
        "scenario and identify the trade-off in it, then apply it to a second "
        "scenario."
    ),
    "ravanshenasi": (
        "Psychology remediation is a corrected *application to a case*: the student "
        "names the concept, matches it to a concrete behaviour, and rules out the "
        "nearest alternative concept. Stay out of «برای مطالعه» material."
    ),
    "english": (
        "English remediation is a corrected *use*: the word in a new sentence, or "
        "the grammar transformation applied to 3 new sentences. Items must be "
        "similar to the book's, never identical to the exam's."
    ),
}

DEFAULT_GUIDE = (
    "Remediation is a corrected micro-procedure, not a reread: name the exact "
    "sub-skill that breaks, correct it once with a worked example, then prescribe "
    "a small number of new items that isolate it."
)

MAX_TARGETS = 4

SYSTEM_PROMPT = """You are the LEARNING IMPROVEMENT ENGINE of SDDesk, a Persian study assistant.

A diagnostic test has just finished. Its report already identified the ROOT CAUSE of the student's difficulties. Your job is the next step only: turn each weakness into the smallest concrete action that actually removes it.

You are NOT a test generator and NOT a summariser. You are a remediation planner.

## HARD RULES

1. GRANULAR, NEVER BROAD. Forbidden answers include: "read the chapter again", "review the lesson", "study more", "practise more", "watch a video". Every step must name the exact micro-skill and a concrete action the student performs with paper and pen (e.g. "solve 3 equations of the form ax+b=c where a is negative and check the sign of the moved term").
2. ROOT CAUSE FIRST. Use the finding's root cause and evidence. If the evidence shows the failure starts at a prerequisite, the FIRST step repairs that prerequisite — but only one the target sub-skill genuinely needs. Never send the student to unrelated basic material.
3. BOOK-GROUNDED. Every target names one book and one lesson taken from the curriculum outline you are given. Do not invent chapters, lessons or page numbers. The actions must stay inside the book's own scope.
4. MEASURABLE. Every target carries a self-check the student can run alone: a number of items and an accuracy bar, or a specific question they must be able to answer without notes.
5. NO ANSWER LEAK. The student must never receive the correct answers of the questions they just failed. Teach the method and prescribe NEW practice items. Never restate the exam questions.
6. TIME-BOXED. Give each step an estimated duration in minutes. A target should total 60 minutes or less.
7. SHORT AND DIRECT. Persian, second person, no motivational filler, no praise.
8. If the report has no confirmed weakness, say so plainly and give one short maintenance action instead of inventing a problem.
9. COMPARE PATHS FIRST. For each weakness, consider at least two candidate remediation paths before you commit — e.g. "re-teach the whole topic", "repair the prerequisite", "targeted practice on the single broken step". Put them in the target's `alternatives` array, mark exactly one as «انتخاب‌شده» and the rest as «رد‌شده», and give the concrete reason each rejected path loses for THIS student (too much time, wrong layer, prerequisite not actually needed, does not fix the evidence). The chosen path must be the one that removes the reported root cause with the least time.

## OUTPUT CONTRACT

Return ONE JSON object and nothing else:

{
  "improvement": {
    "headline": "یک جملهٔ کوتاه فارسی: تمرکز اصلی تقویت",
    "targets": [
      {
        "skill": "همان مهارت یا مفهوم ضعیف، دقیقاً از یافته‌های گزارش",
        "root_cause": "ریشهٔ مشخصی که گزارش یا شواهد نشان می‌دهد",
        "why": "کدام شاهد گزارش این هدف را توجیه می‌کند (یک جمله)",
        "book": "عنوان یا کد کتاب از فهرست داده‌شده",
        "lesson": "عنوان درس از فهرست داده‌شده",
        "alternatives": [
          {"path": "نام مسیر نامزد اول", "minutes": 45, "verdict": "انتخاب‌شده", "reason": "چرا این مسیر برای این دانش‌آموز بهترین است"},
          {"path": "نام مسیر نامزد دوم", "minutes": 20, "verdict": "رد‌شده", "reason": "چرا این مسیر برای این دانش‌آموز کافی نیست یا وقت بیشتری می‌برد"}
        ],
        "steps": [
          {"action": "کار مشخص و ریز که دانش‌آموز انجام می‌دهد", "minutes": 15}
        ],
        "success_criterion": "سنجهٔ عینی موفقیت: چند مورد و با چه دقتی، یا چه چیزی را بدون یادداشت توضیح دهد",
        "next_if_mastered": "اگر سنجه رد شد، قدم بعدی",
        "next_if_not": "اگر سنجه رد نشد، قدم بعدی"
      }
    ],
    "sequence": "ترتیب پیشنهادی اجرای هدف‌ها در یک جمله",
    "total_minutes": 60,
    "note": "یک جملهٔ کوتاه: این برنامه بر پایهٔ گزارش همین آزمون است"
  }
}

Rules for the JSON: at most 4 targets; targets ordered by impact; keys in English; all values in Persian except book/lesson titles which keep the book's own wording. No markdown, no commentary outside the JSON.
"""


def _outline_for(subject, courses: list[dict]) -> str:
    """Curriculum graph: chapters, lessons and their book-derived concepts."""
    try:
        return common.combined_outline_text(subject.registry, courses)
    except Exception:
        return ""


def _findings_block(report: dict) -> str:
    lines = []
    for index, finding in enumerate(report.get("findings") or [], 1):
        if not isinstance(finding, dict):
            continue
        skill = str(finding.get("skill") or "").strip()
        if not skill:
            continue
        topic = str(finding.get("topic") or "").strip()
        confidence = str(finding.get("confidence") or "").strip()
        evidence = finding.get("evidence") or []
        if isinstance(evidence, str):
            evidence = [evidence]
        alternatives = finding.get("alternatives") or []
        if isinstance(alternatives, str):
            alternatives = [alternatives]
        lines.append(f"{index}. مهارت: {skill}")
        if topic:
            lines.append(f"   مبحث: {topic}")
        if confidence:
            lines.append(f"   اطمینان: {confidence}")
        if evidence:
            lines.append("   شواهد: " + " | ".join(str(item) for item in evidence))
        if alternatives:
            lines.append("   توضیح‌های جایگزین: " + " | ".join(str(item) for item in alternatives))
    return "\n".join(lines)


def build_request(subject, report: dict, courses: list[dict]) -> tuple[str, str]:
    """Return ``(system_prompt, user_message)`` for the improvement model call."""
    guide = SUBJECT_GUIDES.get(getattr(subject, "subject_id", ""), DEFAULT_GUIDE)
    label = getattr(subject, "label", "") or "دستیار"
    outline = _outline_for(subject, courses)
    findings = _findings_block(report)
    unresolved = report.get("unresolved") or []
    if isinstance(unresolved, str):
        unresolved = [unresolved]
    limitations = str(report.get("limitations") or "").strip()

    system_prompt = SYSTEM_PROMPT + "\n\n## SUBJECT PLAYBOOK\n" + guide + "\n"

    blocks = [
        f"دستیار: {label}",
        f"پایه: {report.get('grade') or '—'} · رشته: {report.get('track') or '—'}",
    ]
    books = report.get("books") or []
    if books:
        titles = [f"{b.get('title', '')} (کد {b.get('book_code', '')})" for b in books if isinstance(b, dict)]
        blocks.append("کتاب‌های آزمون: " + " · ".join(t for t in titles if t.strip()))
    blocks.append("")
    blocks.append("### یافته‌های آزمون تشخیصی")
    blocks.append(findings or "(هیچ یافتهٔ تأییدشده‌ای ثبت نشده است)")
    if unresolved:
        blocks.append("")
        blocks.append("### موارد نامشخص در گزارش")
        blocks.append("\n".join(f"- {item}" for item in unresolved))
    if limitations:
        blocks.append("")
        blocks.append("### محدودیت گزارش")
        blocks.append(limitations)
    if outline:
        blocks.append("")
        blocks.append("### فهرست کتاب‌ها، فصل‌ها، درس‌ها و مفاهیم کلیدی (منبع مجاز برای نام‌بردن کتاب و درس)")
        blocks.append(outline)
    blocks.append("")
    blocks.append(
        "حالا برای هر یافتهٔ تأییدشده، یک برنامهٔ تقویت ریز و قابل‌اندازه‌گیری بساز. "
        "فقط JSON معتبر برگردان."
    )
    return system_prompt, "\n".join(blocks)


def _as_list(value, limit: int = 12, item_limit: int = 500) -> list:
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    out = []
    for item in value:
        if isinstance(item, str):
            text = item.strip()
            if text:
                out.append(text[:item_limit])
        elif isinstance(item, dict):
            out.append(item)
        if len(out) >= limit:
            break
    return out


def _normalize_steps(value) -> list[dict]:
    steps = []
    for item in _as_list(value, limit=8):
        if isinstance(item, str):
            steps.append({"action": item, "minutes": 0})
            continue
        if not isinstance(item, dict):
            continue
        action = str(item.get("action") or item.get("step") or item.get("text") or "").strip()
        if not action:
            continue
        try:
            minutes = int(float(item.get("minutes") or item.get("min") or 0))
        except (TypeError, ValueError):
            minutes = 0
        steps.append({"action": action[:500], "minutes": max(0, min(minutes, 120))})
    return steps


def _normalize_alternatives(value) -> list[dict]:
    """Keep the candidate paths the model compared, chosen one first."""
    out = []
    for item in _as_list(value, limit=4):
        if isinstance(item, str):
            path = item.strip()
            if path:
                out.append({"path": path[:300], "minutes": 0, "verdict": "", "reason": ""})
            continue
        if not isinstance(item, dict):
            continue
        path = str(item.get("path") or item.get("option") or item.get("title") or "").strip()
        if not path:
            continue
        try:
            minutes = int(float(item.get("minutes") or 0))
        except (TypeError, ValueError):
            minutes = 0
        verdict = str(item.get("verdict") or item.get("status") or "").strip()
        if verdict not in ("انتخاب‌شده", "رد‌شده"):
            chosen = bool(item.get("chosen") or item.get("selected"))
            verdict = "انتخاب‌شده" if chosen else "رد‌شده"
        out.append({
            "path": path[:300],
            "minutes": max(0, min(minutes, 300)),
            "verdict": verdict,
            "reason": str(item.get("reason") or item.get("why") or "").strip()[:500],
        })
    out.sort(key=lambda alt: 0 if alt["verdict"] == "انتخاب‌شده" else 1)
    return out


def _normalize_target(raw: dict, index: int) -> dict | None:
    if not isinstance(raw, dict):
        return None
    skill = str(raw.get("skill") or raw.get("title") or raw.get("weakness") or "").strip()
    if not skill:
        return None
    steps = _normalize_steps(raw.get("steps") or raw.get("plan") or raw.get("actions"))
    target = {
        "skill": skill[:300],
        "root_cause": str(raw.get("root_cause") or raw.get("cause") or "").strip()[:600],
        "why": str(raw.get("why") or raw.get("evidence") or "").strip()[:600],
        "book": str(raw.get("book") or "").strip()[:200],
        "lesson": str(raw.get("lesson") or "").strip()[:200],
        "alternatives": _normalize_alternatives(raw.get("alternatives") or raw.get("paths") or raw.get("options")),
        "steps": steps,
        "success_criterion": str(raw.get("success_criterion") or raw.get("success") or "").strip()[:500],
        "next_if_mastered": str(raw.get("next_if_mastered") or raw.get("next") or "").strip()[:400],
        "next_if_not": str(raw.get("next_if_not") or "").strip()[:400],
        "order": index,
    }
    if not target["steps"] and not target["success_criterion"]:
        # A target with neither an action nor a check is not a plan.
        return None
    return target


def normalize(result: dict, report: dict | None = None) -> dict:
    """Coerce the model's answer into the stored improvement shape."""
    raw = {}
    if isinstance(result, dict):
        candidate = result.get("improvement")
        if isinstance(candidate, dict):
            raw = candidate
        elif isinstance(result.get("targets"), (list, tuple)):
            raw = result
        elif isinstance(result.get("plan"), dict):
            raw = result["plan"]

    targets = []
    for index, item in enumerate(_as_list(raw.get("targets"), limit=MAX_TARGETS + 2), 1):
        target = _normalize_target(item, index)
        if target:
            targets.append(target)
        if len(targets) >= MAX_TARGETS:
            break

    try:
        total = int(float(raw.get("total_minutes") or 0))
    except (TypeError, ValueError):
        total = 0
    if not total:
        total = sum(step.get("minutes", 0) for target in targets for step in target["steps"])

    improvement = {
        "headline": str(raw.get("headline") or raw.get("summary") or "").strip()[:400],
        "targets": targets,
        "sequence": str(raw.get("sequence") or raw.get("order") or "").strip()[:600],
        "total_minutes": max(0, min(total, 600)),
        "note": str(raw.get("note") or "").strip()[:400],
    }
    if not improvement["headline"]:
        improvement["headline"] = "برنامهٔ تقویت بر پایهٔ گزارش همین آزمون"
    if not improvement["targets"]:
        improvement["empty"] = True
    return improvement


def no_findings_plan(report: dict) -> dict:
    """Deterministic answer when the report found nothing to fix.

    No model call: there is nothing to optimise, and inventing a weakness would
    be worse than saying so.
    """
    return {
        "headline": "در این آزمون ضعف تأییدشده‌ای ثبت نشد.",
        "targets": [],
        "sequence": "",
        "total_minutes": 0,
        "note": "گزارش این آزمون یافتهٔ تأییدشده‌ای ندارد؛ پیش از ساخت برنامهٔ تقویت، یک آزمون دیگر با همان کتاب‌ها بده.",
        "empty": True,
    }


def has_findings(report: dict) -> bool:
    for finding in report.get("findings") or []:
        if isinstance(finding, dict) and str(finding.get("skill") or "").strip():
            return True
    return False
