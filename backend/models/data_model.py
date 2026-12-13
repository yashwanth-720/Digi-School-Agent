from datetime import date
from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class ContentType(str, Enum):
    HOMEWORK = "homework"
    NOTES = "notes"
    ANNOUNCEMENT = "announcement"
    ASSIGNMENT = "assignment"
    EXAM = "exam"
    EVENT = "event"

class ContentStatus(str, Enum):
    DRAFT = "draft"
    PUBLISHED = "published"
    ARCHIVED = "archived"

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class SchoolContent(BaseModel):
    content_id: Optional[int] = None  # Auto-increment integer, let SQLite handle it
    teacher_id: str 
    class_name: str  
    subject: Optional[str] = None 
    date_uploaded: date = Field(default_factory=date.today)
    content_type: str 
    title: str  
    description: Optional[str] = None  
    attachment_urls: Optional[List[str]] = []
    status: str = ContentStatus.PUBLISHED.value
    priority: str = Priority.MEDIUM.value
    due_date: Optional[date] = None
    tags: Optional[List[str]] = []
    version: int = 1
    parent_notified: bool = False
    views: int = 0

class TeacherProfile(BaseModel):
    teacher_id: str
    name: str
    subject_specialization: str
    department: str
    email: Optional[str] = None
    phone: Optional[str] = None
    is_active: bool = True
    joined_date: date = Field(default_factory=date.today)

