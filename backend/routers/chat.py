import os
import re
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel, Field

from fastapi.encoders import jsonable_encoder
from services import school_service


router = APIRouter()


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    session_id: Optional[str] = None
    source: str = "database"


def _contents():
    return school_service.get_all_contents()


def _field(item, name, default=None):
    if isinstance(item, dict):
        return item.get(name, default)
    return getattr(item, name, default)


def _markdown_table(rows, columns):
    if not rows:
        return ""
    headers = [str(column).replace("_", " ").title() for column in columns]
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(columns)) + "|"]
    for row in rows[:10]:
        values = []
        for column in columns:
            value = row.get(column, "")
            values.append(str(value if value not in (None, "") else "-").replace("|", "\\|"))
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def _format_items(contents, empty_message):
    if not contents:
        return empty_message
    rows = [jsonable_encoder(item) for item in contents]
    table = _markdown_table(rows, ["title", "subject", "class_name", "teacher_id", "date_uploaded"])
    return f"### Found {len(rows)} item(s)\n\n{table}"


def _deterministic_answer(message: str) -> tuple[str, str]:
    text = message.strip()
    lower = text.lower()
    contents = _contents()

    if re.search(r"\b(hi|hello|hey)\b", lower):
        return (
            "Hello! I can help you review homework, notes, announcements, teacher activity, and school analytics.\n\n"
            "Try asking: **Show today's homework**, **Summarize all announcements**, or **Which class has the most uploads?**",
            "assistant",
        )

    if any(word in lower for word in ("what can you do", "help", "capabilities")):
        return (
            "I can search and summarize school content, show homework by date, list announcements, "
            "compare classes and subjects, report teacher activity, and help create or update records.\n\n"
            "**Examples:**\n- Show today's homework\n- Find science notes\n- Create an announcement for Grade 5\n- Show school analytics",
            "assistant",
        )

    if re.search(r"\b(total|how many|count)\b", lower) and any(word in lower for word in ("content", "upload", "item")):
        return f"The school database currently contains **{len(contents)}** content items.", "database"

    if "analytics" in lower or "overview" in lower or "dashboard" in lower:
        analytics = school_service.get_content_analytics()
        return (
            f"### School Overview\n\n"
            f"- **Total content:** {analytics.get('total_content_count', 0)}\n"
            f"- **Top subject:** {analytics.get('top_subject', 'None')}\n"
            f"- **Top class:** {analytics.get('top_class', 'None')}\n"
            f"- **Most active teacher:** {analytics.get('top_teacher', 'None')}",
            "database",
        )

    if "class" in lower and "most" in lower:
        result = school_service.get_class_with_most_uploads()
        name = result.get("class_with_most_uploads")
        count = result.get("upload_count")
        return (f"**{name}** has the most uploads, with **{count}** items." if name else "No class uploads found.", "database")

    if "announcement" in lower:
        announcements = [item for item in contents if str(_field(item, "content_type", "")).lower() == "announcement"]
        if re.search(r"\b(today|current|latest|all|show|list)\b", lower):
            answer = _format_items(announcements, "No announcements are available.")
            if announcements:
                answer = "### Announcements\n\n" + answer
            return answer, "database"

    if "homework" in lower:
        target = date.today()
        if "yesterday" in lower:
            target = date.today() - timedelta(days=1)
        elif "tomorrow" in lower:
            target = date.today() + timedelta(days=1)
        else:
            iso_match = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lower)
            if iso_match:
                try:
                    target = date.fromisoformat(iso_match.group(1))
                except ValueError:
                    pass

        homework = [
            item for item in contents
            if str(_field(item, "content_type", "")).lower() == "homework"
            and str(_field(item, "date_uploaded", "")) == target.isoformat()
        ]
        if homework:
            return f"### Homework for {target.isoformat()}\n\n" + _format_items(homework, ""), "database"
        return f"No homework is recorded for **{target.isoformat()}**.", "database"

    if "list" in lower or "show" in lower or "all" in lower:
        return _format_items(contents, "The database is empty."), "database"

    if "search" in lower or "find" in lower or "notes" in lower:
        stop_words = {"search", "find", "show", "me", "the", "all", "please", "for", "about", "notes", "content"}
        keywords = " ".join(word for word in re.findall(r"[A-Za-z0-9]+", lower) if word not in stop_words)
        result = school_service.search_content(keywords) if keywords else {"results": [], "result_count": 0}
        matches = result.get("results", [])
        if matches:
            return _format_items(matches, "No matching content found."), "database"
        return "No matching content was found in the database.", "database"

    return "", ""


def _gemini_answer(message: str, context: str) -> Optional[str]:
    api_key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None
    try:
        from google import genai

        client = genai.Client(api_key=api_key)
        prompt = (
            "You are a helpful Digi School assistant. Answer accurately and concisely. "
            "Use only the verified school database context below. If the context does not "
            "answer the question, say what information is missing and suggest a useful follow-up.\n\n"
            f"Database context:\n{context}\n\nUser question:\n{message}"
        )
        response = client.models.generate_content(model="gemini-2.0-flash", contents=prompt)
        return getattr(response, "text", None)
    except Exception:
        return None


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    answer, source = _deterministic_answer(request.message)
    if not answer:
        contents = _contents()
        context = jsonable_encoder(contents[:50])
        answer = _gemini_answer(request.message, str(context))
        if answer:
            source = "gemini"
        else:
            answer = (
                "I can help with school content, homework, announcements, searches, and analytics. "
                "I do not have enough specific database context for that question. "
                "Try: **Show today's homework**, **Search science notes**, or **Show school analytics**."
            )
            source = "assistant"

    return ChatResponse(response=answer, session_id=request.session_id, source=source)
